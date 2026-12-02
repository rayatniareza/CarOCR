"""Content-tight ROI transforms and bounded recognition profiles."""
from PIL import Image, ImageOps

VERSION = "tight-roi/1"


def prepare(crop, scale=3):
    gray = ImageOps.autocontrast(crop.convert("L"))
    mask = gray.point(lambda v: 255 if v < 160 else 0)
    box = mask.getbbox()
    if box is None:
        box = (0, 0, crop.width, crop.height)
    # Keep a small source margin; don't erode dots or threshold OCR pixels.
    x0, y0, x1, y1 = box
    box = (max(0, x0 - 2), max(0, y0 - 2), min(crop.width, x1 + 2), min(crop.height, y1 + 2))
    inner = gray.crop(box)
    image = ImageOps.expand(inner.resize((inner.width * scale, inner.height * scale),
                                         Image.Resampling.LANCZOS), border=16, fill="white")
    return image, {"version": VERSION, "innerBox": list(box), "scale": scale, "border": 16}


def profiles(kind):
    if kind == "latin":
        return [
            {"languages": ["eng"], "psm": 7, "scale": 3, "identifier": True},
            {"languages": ["eng"], "psm": 6, "scale": 4, "identifier": True},
        ]
    if kind == "digits":
        return [
            {"languages": ["fas"], "psm": 7, "scale": 3},
            {"languages": ["eng"], "psm": 7, "scale": 4},
            {"languages": ["fas"], "psm": 13, "scale": 4,
             "whitelist": "0123456789۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩"},
        ]
    if kind in {"text", "mixed"}:
        return [{"languages": ["fas", "eng"], "psm": 8, "scale": 2}]
    return [
        {"languages": ["fas", "eng"], "psm": 7, "scale": 3},
        {"languages": ["fas", "eng"], "psm": 6, "scale": 4},
    ]
