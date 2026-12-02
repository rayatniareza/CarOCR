"""Projection segmentation: observed ink only, no inferred missing glyphs."""
from PIL import ImageOps


def ink_runs(image):
    gray = ImageOps.autocontrast(image.convert("L"))
    mask = gray.point(lambda v: 255 if v < 170 else 0)
    bounds = mask.getbbox()
    if bounds is None:
        return []
    runs, start = [], None
    for x in range(bounds[0], bounds[2]):
        ink = mask.crop((x, bounds[1], x + 1, bounds[3])).getbbox() is not None
        if ink and start is None:
            start = x
        if not ink and start is not None:
            runs.append([start, bounds[1], x, bounds[3]])
            start = None
    if start is not None:
        runs.append([start, bounds[1], bounds[2], bounds[3]])
    return runs


def plate_groups(image):
    runs = ink_runs(image)
    if len(runs) < 4:
        return []
    # Three observed word gaps separate the four supported civilian components.
    gaps = sorted(((runs[i + 1][0] - runs[i][2], i) for i in range(len(runs) - 1)), reverse=True)[:3]
    if min(gap for gap, _ in gaps) < 3:
        return []
    splits = sorted(i for _, i in gaps) + [len(runs) - 1]
    result, start = [], 0
    for end in splits:
        result.append([runs[start][0], runs[start][1], runs[end][2], runs[end][3]])
        start = end + 1
    return result
