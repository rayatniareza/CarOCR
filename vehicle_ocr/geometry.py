"""Deterministic projective geometry, with explicit coordinate provenance."""
import math

from PIL import Image, ImageChops

VERSION = "projective-landmarks/2"


def project(matrix, point):
    x, y = point
    divisor = matrix[6] * x + matrix[7] * y + 1
    if abs(divisor) < 1e-8:
        raise ValueError("Degenerate projective transform")
    return [(matrix[0] * x + matrix[1] * y + matrix[2]) / divisor,
            (matrix[3] * x + matrix[4] * y + matrix[5]) / divisor]


def homography(source, destination):
    """Solve eight coefficients mapping four source points to destination."""
    rows = []
    for (x, y), (u, v) in zip(source, destination):
        rows.extend(([x, y, 1, 0, 0, 0, -u * x, -u * y, u],
                     [0, 0, 0, x, y, 1, -v * x, -v * y, v]))
    for column in range(8):
        pivot = max(range(column, 8), key=lambda row: abs(rows[row][column]))
        if abs(rows[pivot][column]) < 1e-8:
            raise ValueError("Degenerate landmark geometry")
        rows[column], rows[pivot] = rows[pivot], rows[column]
        scale = rows[column][column]
        rows[column] = [value / scale for value in rows[column]]
        for row in range(8):
            if row != column:
                scale = rows[row][column]
                rows[row] = [a - scale * b for a, b in zip(rows[row], rows[column])]
    result = [row[8] for row in rows]
    if not all(math.isfinite(value) for value in result):
        raise ValueError("Nonfinite transform")
    return result


def validate_quad(points, size):
    w, h = size
    if any(not (0 <= x < w and 0 <= y < h) for x, y in points):
        raise ValueError("Landmarks outside image")
    crosses = []
    for i in range(4):
        a, b, c = points[i], points[(i + 1) % 4], points[(i + 2) % 4]
        crosses.append((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
    if not (all(c > 0 for c in crosses) or all(c < 0 for c in crosses)):
        raise ValueError("Nonconvex landmarks")
    area = abs(sum(points[i][0] * points[(i + 1) % 4][1] -
                   points[(i + 1) % 4][0] * points[i][1] for i in range(4))) / 2
    if area < w * h * 0.25:
        raise ValueError("Card too small or extreme perspective")


def color_landmarks(image, landmarks):
    small = image.copy()
    small.thumbnail((500, 500))
    points = []
    for landmark in landmarks:
        # Chromatic direction is invariant to global contrast/brightness changes.
        # A nonzero chroma floor and existing geometric/anchor checks still apply.
        color = landmark["color"]
        low, high = min(color), max(color)
        target = [(v - low) / max(1, high - low) for v in color]
        data = bytearray()
        for rgb in small.get_flattened_data():
            minimum, maximum = min(rgb), max(rgb)
            chroma = maximum - minimum
            matched = chroma >= 6 and max(abs((v - minimum) / chroma - t)
                                         for v, t in zip(rgb, target)) < .18
            data.append(255 if matched else 0)
        mask = Image.frombytes("L", small.size, bytes(data))
        box = mask.getbbox()
        if not box:
            raise ValueError("Missing color landmark")
        x0, y0, x1, y1 = box
        if (x1 - x0) * (y1 - y0) > small.width * small.height * 0.01:
            raise ValueError("Ambiguous color landmark")
        if sum(mask.crop(box).histogram()[128:]) < (x1 - x0) * (y1 - y0) * 0.55:
            raise ValueError("Fragmented color landmark")
        points.append([(x0 + x1) / 2 * image.width / small.width,
                       (y0 + y1) / 2 * image.height / small.height])
    validate_quad(points, image.size)
    return points


def rectification(image, landmarks, points, size):
    canonical = [[item["point"][0] * size[0], item["point"][1] * size[1]] for item in landmarks]
    inverse = homography(canonical, points)
    forward = homography(points, canonical)
    # Guard the entire frame as well as landmarks, including projective poles.
    corners = [project(inverse, p) for p in ((0, 0), (size[0] - 1, 0),
                                            (size[0] - 1, size[1] - 1), (0, size[1] - 1))]
    if any(not (-image.width * .1 <= x <= image.width * 1.1 and
                -image.height * .1 <= y <= image.height * 1.1) for x, y in corners):
        raise ValueError("Card boundary clipped or geometry unsafe")
    aligned = image.transform(tuple(size), Image.Transform.PERSPECTIVE, inverse,
                              Image.Resampling.BICUBIC, fillcolor="white")
    return aligned, {"version": VERSION, "inputFrame": "canonical_image_pixels",
                     "outputFrame": "template_pixels", "forward": forward, "inverse": inverse,
                     "sourceLandmarks": points, "templateLandmarks": canonical,
                     "sourcePolygon": corners}


def pixels(region, size):
    x0, y0, x1, y1 = region
    return [round(x0 * size[0]), round(y0 * size[1]), round(x1 * size[0]), round(y1 * size[1])]


def region_tokens(recognition, region, size):
    x0, y0, x1, y1 = pixels(region, size)
    return [token for token in recognition.get("tokens", [])
            if x0 <= token["box"][0] + token["box"][2] / 2 <= x1 and
            y0 <= token["box"][1] + token["box"][3] / 2 <= y1]
