"""Synthetic fixture text renderer, not part of document recognition."""
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features


def verify_font(path):
    if not Path(path).is_file():
        raise ValueError("Configured font does not exist")
    font = ImageFont.truetype(str(path), 38)
    missing = bytes(font.getmask("\u0378"))  # Unassigned codepoint/.notdef.
    required = "کارتسواریبنزینسفیدآزمایشی۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩"
    if any(bytes(font.getmask(char)) == missing for char in set(required)):
        raise ValueError("Configured font lacks required Persian/digit glyphs")
    return font.getname()[0]


def render_text(text, size, font_path, font_size=38):
    rtl = any("\u0600" <= char <= "\u06ff" and char.isalpha() for char in text)
    if rtl and not features.check_feature("raqm"):
        if os.name != "nt":
            raise RuntimeError("Persian fixture rendering requires RAQM or Windows complex-script rendering")
        return _windows_text(text, size, font_path, font_size)
    font = ImageFont.truetype(str(font_path), font_size,
                              layout_engine=ImageFont.Layout.RAQM if features.check_feature("raqm") else ImageFont.Layout.BASIC)
    image = Image.new("RGB", tuple(size), "white")
    kwargs = {"direction": "rtl", "language": "fa"} if rtl else {}
    ImageDraw.Draw(image).text((8, 4), text, fill="black", font=font, **kwargs)
    return image, {"backend": "pillow-raqm" if rtl else "pillow",
                   "rtl": rtl, "shapedWidth": font.getlength(text, **kwargs)}


def _windows_text(text, size, font_path, font_size):
    # GDI's DrawText uses Windows complex-script shaping/bidi. This avoids
    # falsely claiming that Pillow BASIC layout renders connected Persian.
    import ctypes
    from ctypes import wintypes as w
    from .windows import _function

    gdi = ctypes.WinDLL("gdi32", use_last_error=True)
    user = ctypes.WinDLL("user32", use_last_error=True)
    add_font = _function(gdi, "AddFontResourceExW", [w.LPCWSTR, w.DWORD, w.LPVOID], ctypes.c_int)
    remove_font = _function(gdi, "RemoveFontResourceExW", [w.LPCWSTR, w.DWORD, w.LPVOID])
    create_dc = _function(gdi, "CreateCompatibleDC", [w.HDC], w.HDC)
    delete_dc = _function(gdi, "DeleteDC", [w.HDC])
    select = _function(gdi, "SelectObject", [w.HDC, w.HGDIOBJ], w.HGDIOBJ)
    delete = _function(gdi, "DeleteObject", [w.HGDIOBJ])
    create_font = _function(gdi, "CreateFontW",
                            [ctypes.c_int] * 5 + [w.DWORD] * 8 + [w.LPCWSTR], w.HANDLE)
    create_bitmap = _function(gdi, "CreateDIBSection",
                              [w.HDC, w.LPVOID, w.UINT, ctypes.POINTER(w.LPVOID), w.HANDLE, w.DWORD], w.HANDLE)
    set_color = _function(gdi, "SetTextColor", [w.HDC, w.DWORD], w.DWORD)
    set_mode = _function(gdi, "SetBkMode", [w.HDC, ctypes.c_int], ctypes.c_int)
    draw = _function(user, "DrawTextW", [w.HDC, w.LPCWSTR, ctypes.c_int, ctypes.POINTER(w.RECT), w.UINT], ctypes.c_int)
    flush = _function(gdi, "GdiFlush", [])

    class BitmapInfo(ctypes.Structure):
        _fields_ = [("size", w.DWORD), ("width", w.LONG), ("height", w.LONG),
                    ("planes", w.WORD), ("bit_count", w.WORD), ("compression", w.DWORD),
                    ("image_size", w.DWORD), ("xppm", w.LONG), ("yppm", w.LONG),
                    ("used", w.DWORD), ("important", w.DWORD)]

    family = verify_font(font_path)
    if not add_font(str(Path(font_path).absolute()), 0x10, None):
        raise OSError("Unable to load private fixture font")
    dc = bitmap = font = old_bitmap = old_font = None
    try:
        width, height = size
        dc = create_dc(None)
        if not dc:
            raise OSError("Unable to create fixture drawing context")
        info = BitmapInfo(ctypes.sizeof(BitmapInfo), width, -height, 1, 32, 0, width * height * 4, 0, 0, 0, 0)
        bits = w.LPVOID()
        bitmap = create_bitmap(dc, ctypes.byref(info), 0, ctypes.byref(bits), None, 0)
        if not bitmap:
            raise OSError("Unable to create fixture bitmap")
        old_bitmap = select(dc, bitmap)
        font = create_font(-font_size, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 4, 0, family)
        if not font:
            raise OSError("Unable to create fixture font")
        old_font = select(dc, font)
        ctypes.memset(bits, 255, width * height * 4)
        set_color(dc, 0)
        set_mode(dc, 1)
        flags = 0x20 | 0x800 | 0x20000  # SINGLELINE | NOPREFIX | RTLREADING
        measured = w.RECT(0, 0, width, height)
        if not draw(dc, text, len(text), ctypes.byref(measured), flags | 0x400):
            raise OSError("Unable to measure shaped fixture text")
        rect = w.RECT(8, 4, width - 8, height - 4)
        if not draw(dc, text, len(text), ctypes.byref(rect), flags):
            raise OSError("Unable to render shaped fixture text")
        flush()
        image = Image.frombytes("RGB", (width, height), ctypes.string_at(bits, width * height * 4), "raw", "BGRX")
        return image, {"backend": "windows-gdi", "rtl": True, "shapedWidth": measured.right - measured.left,
                       "family": family}
    finally:
        if old_font:
            select(dc, old_font)
        if old_bitmap:
            select(dc, old_bitmap)
        if font:
            delete(font)
        if bitmap:
            delete(bitmap)
        if dc:
            delete_dc(dc)
        remove_font(str(Path(font_path).absolute()), 0x10, None)
