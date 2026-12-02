"""Bounded local image canonicalization. No image files are retained."""
import io
import json
import os
import subprocess
import sys
import warnings

from .errors import ServiceError
from .child import OutputLimit, environment, run

MAX_IMAGE = 5 * 1024 * 1024
MAX_PIXELS = 12_000_000
VERSION = "canonical-rgb/1"


def preprocess(data, media_type):
    if len(data) > MAX_IMAGE:
        raise ServiceError("image_too_large", 413)
    signatures = {"image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff"}
    if media_type not in signatures or not data.startswith(signatures[media_type]):
        raise ServiceError("unsupported_image", 415)
    try:
        status, output, _ = run(
            [sys.executable, "-B", "-m", "vehicle_ocr.imaging"],
            data, environment(), timeout=10, stdout_limit=40 * 1024**2,
        )
    except subprocess.TimeoutExpired:
        raise ServiceError("image_timeout", 504) from None
    except (OSError, OutputLimit):
        raise ServiceError("image_worker_failed", 503) from None
    if status == 2:
        raise ServiceError("invalid_image", 422)
    if status == 3:
        raise ServiceError("image_too_large", 413)
    header, sep, png = output.partition(b"\n")
    if (status or not sep or len(header) > 8192
            or not png.startswith(signatures["image/png"])):
        raise ServiceError("image_worker_failed", 503)
    return png, json.loads(header)


def _worker():
    import PIL
    from PIL import Image, ImageFile, ImageOps

    if os.name == "nt":
        from .windows import limit_worker
        limit_worker()
    else:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
        if sys.platform.startswith("linux"):
            resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2,) * 2)
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    ImageFile.LOAD_TRUNCATED_IMAGES = False
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    data = sys.stdin.buffer.read(MAX_IMAGE + 1)
    if len(data) > MAX_IMAGE:
        return 3
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG")) as image:
            w, h = image.size
            if w * h > MAX_PIXELS or max(w, h) > 8192:
                return 3
            if getattr(image, "is_animated", False) or image.mode in {"I", "I;16", "F"}:
                return 2
            image.verify()
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG")) as image:
            image.load()
            orientation = image.getexif().get(274, 1)
            if not isinstance(orientation, int) or not 1 <= orientation <= 8:
                orientation = None
            corrected = ImageOps.exif_transpose(image)
            rgb = Image.new("RGB", corrected.size, "white")
            rgba = corrected.convert("RGBA")
            rgb.paste(rgba, mask=rgba.getchannel("A"))
            reference = rgb.convert("L")
            reference.thumbnail((512, 512))
            bins = reference.histogram()
            total = reference.width * reference.height
            metadata = {
                "version": VERSION, "decoderVersion": PIL.__version__,
                "format": image.format, "sourceSize": [w, h], "size": list(rgb.size),
                "coordinateFrame": "canonical_image_pixels", "exifOrientation": orientation,
                "detectedSide": None,
                "quality": {"scope": "whole_image", "disposition": "not_assessed",
                            "darkFraction": sum(bins[:8]) / total,
                            "brightFraction": sum(bins[248:]) / total,
                            "glare": None, "blur": None, "perspective": None,
                            "occlusion": None, "cardBoundary": None},
            }
            output = io.BytesIO()
            rgb.save(output, format="PNG")
    except (Image.DecompressionBombWarning, Image.DecompressionBombError):
        return 3
    except (OSError, ValueError, SyntaxError, TypeError):
        return 2
    sys.stdout.buffer.write(json.dumps(metadata).encode() + b"\n")
    sys.stdout.buffer.write(output.getbuffer())
    return 0


if __name__ == "__main__":
    raise SystemExit(_worker())
