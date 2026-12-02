"""Replaceable recognition adapter; uses a trusted local Tesseract binary."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from typing import Protocol

from .errors import ServiceError
from .child import OutputLimit, environment, run


class Recognizer(Protocol):
    def recognize(self, image: bytes) -> dict: ...
    def recognize_region(self, image: bytes, profile: dict, timeout: float = 15) -> dict: ...


def resolve_executable(executable=None):
    """Explicit CLI/API argument, then TESSERACT_CMD, then legacy env/PATH."""
    return shutil.which(executable or os.environ.get("TESSERACT_CMD") or
                        os.environ.get("TESSERACT_EXECUTABLE") or "tesseract")


class Tesseract:
    def __init__(self, executable=None, tessdata=None):
        self.executable = resolve_executable(executable)
        self.env = environment(OMP_THREAD_LIMIT="1", LC_ALL="C")
        version, _ = self._run(["--version"])
        self.version = version.decode(errors="replace").partition("\n")[0]
        if not self.version.startswith("tesseract "):
            raise ServiceError("ocr_unavailable", 503)
        self.languages = ["fas", "eng"]
        if tessdata is None:
            listed, _ = self._run(["--list-langs"])
            # Tesseract 5 prints the model directory in quotes in this header.
            header = listed.decode(errors="replace").partition("\n")[0]
            parts = header.split('"')
            if not header.startswith("List of available languages") or len(parts) != 3:
                raise ServiceError("ocr_model_directory_required", 503)
            tessdata = parts[1]
        self.tessdata = str(Path(tessdata).resolve())
        try:
            self.model_versions = {}
            for language in self.languages:
                with (Path(self.tessdata) / f"{language}.traineddata").open("rb") as handle:
                    self.model_versions[language] = hashlib.file_digest(handle, "sha256").hexdigest()
        except OSError:
            raise ServiceError("ocr_unavailable", 503) from None

    def _run(self, args, image=b"", timeout=15):
        if self.executable is None:
            raise ServiceError("ocr_unavailable", 503)
        try:
            status, stdout, stderr = run(
                [self.executable, *args], image, self.env, timeout=timeout,
                stdout_limit=4 * 1024**2, stderr_limit=64 * 1024,
            )
        except OSError:
            raise ServiceError("ocr_unavailable", 503) from None
        except subprocess.TimeoutExpired:
            raise ServiceError("ocr_timeout", 504) from None
        except OutputLimit:
            raise ServiceError("ocr_output_too_large", 502) from None
        if b"Failed loading language" in stderr or b"Error opening data file" in stderr:
            raise ServiceError("ocr_unavailable", 503)
        if status:
            raise ServiceError("ocr_failed", 502)
        return stdout, stderr

    def recognize(self, image):
        return self.recognize_region(image, {"languages": self.languages, "psm": 11})

    def recognize_region(self, image, profile, timeout=15):
        languages = profile.get("languages", self.languages)
        psm = profile.get("psm", 7)
        whitelist = profile.get("whitelist")
        if not set(languages) <= set(self.languages) or psm not in {6, 7, 8, 10, 11, 13}:
            raise ValueError("Unsupported OCR profile")
        args = [
            "stdin", "stdout", "--tessdata-dir", self.tessdata,
            "-l", "+".join(languages), "--oem", "1", "--psm", str(psm),
        ]
        if whitelist:
            args.extend(["-c", "tessedit_char_whitelist=" + whitelist])
        if profile.get("identifier"):
            args.extend(["-c", "load_system_dawg=0", "-c", "load_freq_dawg=0"])
        output, _ = self._run([*args, "tsv"], image, timeout=timeout)
        try:
            tsv = output.decode("utf-8")
            tokens = parse_tsv(tsv)
        except (ValueError, UnicodeError):
            raise ServiceError("ocr_invalid_output", 502) from None
        lines = {}
        for token in tokens:
            lines.setdefault(token["lineId"], []).append(token["text"])
        return {
            "engine": "tesseract", "engineVersion": self.version,
            "modelVersion": {key: self.model_versions[key] for key in languages}, "languages": languages,
            "settings": {"oem": 1, "psm": psm, "whitelist": whitelist,
                         "identifier": bool(profile.get("identifier"))},
            "rawScoreScale": "0–100 engine score; not calibrated",
            "rawTsv": tsv, "rawText": "\n".join(" ".join(words) for words in lines.values()),
            "tokens": tokens, "calibratedConfidence": None,
        }


def parse_tsv(tsv):
    header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"
    rows = tsv.replace("\r\n", "\n").split("\n")
    if not rows or rows[0] != header:
        raise ValueError("bad TSV header")
    tokens = []
    for row in filter(None, rows[1:]):
        cols = row.split("\t", 11)
        if len(cols) != 12:
            raise ValueError("bad TSV row")
        if cols[0] != "5" or not cols[11]:
            continue
        score = float(cols[10])
        box = list(map(int, cols[6:10]))
        if not 0 <= score <= 100 or min(box) < 0:
            raise ValueError("bad TSV geometry or score")
        tokens.append({"text": cols[11], "box": box, "rawScore": score,
                       "lineId": ":".join(cols[1:5])})
    return tokens
