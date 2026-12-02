"""Trusted local, versioned template registry. No inferred official layouts."""
import hashlib
import json
import math
from pathlib import Path
import re

from .validation import ALL_FIELDS, safe_identifier_pattern

VERSION = "template-registry/1"


def label_key(text):
    return re.sub(r"\W+", "", text, flags=re.UNICODE).casefold()


def _region(value):
    return (isinstance(value, list) and len(value) == 4 and
            all(isinstance(v, (int, float)) and math.isfinite(v) for v in value) and
            0 <= value[0] < value[2] <= 1 and 0 <= value[1] < value[3] <= 1)


class TemplateRegistry:
    def __init__(self, path=None):
        self.templates, self.digest = [], None
        if path is None:
            return  # Default: do not advertise support for any real layouts.
        raw = Path(path).read_bytes()
        if len(raw) > 1024**2:
            raise ValueError("Template registry too large")
        data = json.loads(raw)
        if data.get("schemaVersion") != VERSION or not 1 <= len(data["templates"]) <= 8:
            raise ValueError("Unsupported template registry")
        self.digest = hashlib.sha256(raw).hexdigest()
        ids = set()
        for template in data["templates"]:
            if (not isinstance(template["id"], str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", template["id"])
                    or not isinstance(template["version"], str)
                    or template["id"] in ids or template["side"] not in {"front", "back"}):
                raise ValueError("Duplicate template or invalid side")
            ids.add(template["id"])
            if template.get("kind") not in {"synthetic", "real"} or not template.get("source"):
                raise ValueError("Template needs kind and provenance")
            if template["kind"] == "real" and not template.get("approvedReference"):
                raise ValueError("Real template requires an approved reference")
            width, height = template["size"]
            if not (type(width) is int and type(height) is int and
                    256 <= width <= 2400 and 256 <= height <= 2400 and width * height <= 4_000_000):
                raise ValueError("Template raster out of bounds")
            alignment = template["alignment"]
            if alignment["kind"] not in {"color_fiducials", "text_anchors"} or len(alignment["landmarks"]) != 4:
                raise ValueError("Four alignment landmarks required")
            if alignment["kind"] == "color_fiducials" and template["kind"] != "synthetic":
                raise ValueError("Color fiducials are synthetic-only, not an Iranian layout assumption")
            for landmark in alignment["landmarks"]:
                if len(landmark["point"]) != 2 or not all(0 <= p <= 1 for p in landmark["point"]):
                    raise ValueError("Invalid landmark")
                if alignment["kind"] == "color_fiducials":
                    if len(landmark["color"]) != 3 or not all(0 <= c <= 255 for c in landmark["color"]):
                        raise ValueError("Invalid fiducial color")
                elif not landmark.get("text"):
                    raise ValueError("Text landmark needs an exact unique token")
            if not template.get("anchors") or len(template["anchors"]) > 8:
                raise ValueError("Template identification anchors required")
            for anchor in template["anchors"]:
                if not anchor["text"] or not _region(anchor["region"]):
                    raise ValueError("Invalid identification anchor")
            if not 1 <= len(template["fields"]) <= len(ALL_FIELDS):
                raise ValueError("Invalid field count")
            for key, spec in template["fields"].items():
                if spec.get("bidiPolicy") not in {None, "rtl_phrase_latin_suffix"}:
                    raise ValueError("Unsupported bidi canonicalization policy")
                if key not in ALL_FIELDS or not _region(spec["region"]) or not _region(spec["labelRegion"]):
                    raise ValueError("Invalid field regions")
                if not spec.get("label") or spec["profile"] not in {"text", "latin", "digits", "mixed", "plate"}:
                    raise ValueError("Invalid field profile")
            rules = template.get("validation", {})
            for key, vocabulary in rules.get("vocabularies", {}).items():
                if key not in ALL_FIELDS or not isinstance(vocabulary, list) or not all(
                        isinstance(v, str) and 0 < len(v) <= 128 for v in vocabulary):
                    raise ValueError("Invalid controlled vocabulary")
            for key, mapping in rules.get("vocabularyMappings", {}).items():
                if key not in ALL_FIELDS or not mapping.get("version") or not isinstance(mapping.get("mapping"), dict):
                    raise ValueError("Versioned controlled-vocabulary mapping required")
                if not all(isinstance(k, str) and isinstance(v, str) and len(k) <= 128 and len(v) <= 128
                           for k, v in mapping["mapping"].items()):
                    raise ValueError("Invalid vocabulary mapping")
            for key, pattern in rules.get("manufacturerPatterns", {}).items():
                if key not in ALL_FIELDS or not pattern.get("source") or not safe_identifier_pattern(pattern.get("pattern")):
                    raise ValueError("Manufacturer pattern needs a documented source and bounded expression")
                re.compile(pattern["pattern"])  # Operator-trusted configuration, never request input.
            if "year" in rules:
                year = rules["year"]
                if not year.get("calendar") or not (type(year["min"]) is int and type(year["max"]) is int
                                                   and 0 < year["min"] <= year["max"] <= 9999):
                    raise ValueError("Year rule requires explicit calendar and range")
            self.templates.append(template)
