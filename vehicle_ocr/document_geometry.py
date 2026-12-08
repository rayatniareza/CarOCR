"""Opt-in document-plane geometry; no OCR or official-layout assumptions."""
import math
import statistics
from collections import deque

from PIL import Image, ImageChops, ImageFilter

from .geometry import homography, project

VERSION = "document-plane/1"
IDENTITY = [1, 0, 0, 0, 1, 0, 0, 0]


def compose(*transforms):
    """Apply the transforms in argument order."""
    result = IDENTITY[:]
    for transform in transforms:
        a, b = transform + [1], result + [1]
        product = [sum(a[row * 3 + k] * b[k * 3 + col] for k in range(3))
                   for row in range(3) for col in range(3)]
        if abs(product[8]) < 1e-9:
            raise ValueError("Unsafe projective origin")
        result = [v / product[8] for v in product[:8]]
    return result


def inverse(matrix):
    a, b, c, d, e, f, g, h = matrix
    result = [e - f * h, c * h - b, b * f - c * e,
              f * g - d, a - c * g, c * d - a * f,
              d * h - e * g, b * g - a * h, a * e - b * d]
    determinant = a * result[0] + b * result[3] + c * result[6]
    if abs(determinant) < 1e-12 or abs(result[8]) < 1e-12:
        raise ValueError("Degenerate inverse geometry")
    return [v / result[8] for v in result[:8]]


def exif_transform(orientation, width, height):
    """Continuous pixel-edge coordinates, not pixel-center indices."""
    return {
        1: IDENTITY, 2: [-1, 0, width, 0, 1, 0, 0, 0],
        3: [-1, 0, width, 0, -1, height, 0, 0],
        4: [1, 0, 0, 0, -1, height, 0, 0],
        5: [0, 1, 0, 1, 0, 0, 0, 0],
        6: [0, -1, height, 1, 0, 0, 0, 0],
        7: [0, -1, height, -1, 0, width, 0, 0],
        8: [0, 1, 0, -1, 0, width, 0, 0],
    }.get(orientation, IDENTITY)[:]


def rotation_transform(angle, size):
    width, height = size
    return {0: IDENTITY, 90: [0, 1, 0, -1, 0, width, 0, 0],
            180: [-1, 0, width, 0, -1, height, 0, 0],
            270: [0, -1, height, 1, 0, 0, 0, 0]}[angle][:]


def area(polygon):
    return abs(sum(polygon[i][0] * polygon[(i + 1) % len(polygon)][1] -
                   polygon[(i + 1) % len(polygon)][0] * polygon[i][1]
                   for i in range(len(polygon)))) / 2 if len(polygon) > 2 else 0


def hull(points):
    points = sorted(set(map(tuple, points)))
    def cross(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    lower, upper = [], []
    for sequence, output in ((points, lower), (list(reversed(points)), upper)):
        for p in sequence:
            while len(output) >= 2 and cross(output[-2], output[-1], p) <= 0:
                output.pop()
            output.append(p)
    return lower[:-1] + upper[:-1]


def validate_corners(points, size):
    if len(points) != 4 or len(hull(points)) != 4:
        raise ValueError("Four distinct convex corners required")
    if any(not (0 <= x <= size[0] and 0 <= y <= size[1]) for x, y in points):
        raise ValueError("Corners outside image")
    if area(points) < size[0] * size[1] * .04:
        raise ValueError("Card too small for controlled registration")


def detect_boundary(image, max_size=600, edge_guard=2):
    """Uniform-border contrast + components + convex hull quadrilateral.

    Explicitly abstains on textured/low-contrast background, clipping or multiple
    card-sized components. This is a bounded classical prototype, not a trained
    general detector. Tight crops require explicit manual corners.
    """
    small = image.convert("RGB")
    small.thumbnail((max_size, max_size))
    width, height = small.size
    pixels = small.load()
    border = [pixels[x, y] for x in range(width) for y in (0, height - 1)]
    border += [pixels[x, y] for y in range(height) for x in (0, width - 1)]
    background = tuple(round(statistics.median(p[c] for p in border)) for c in range(3))
    deviations = [max(abs(v - b) for v, b in zip(p, background)) for p in border]
    if statistics.median(deviations) > 18 or sum(d > 35 for d in deviations) > len(border) * .15:
        raise ValueError("background_or_tight_crop_ambiguous")
    diff = ImageChops.difference(small, Image.new("RGB", small.size, background))
    r, g, b = diff.split()
    mask = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > 35 else 0)
    # Close small text holes without pretending missing external edges exist.
    mask = mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    data = bytearray(mask.tobytes())
    components = []
    for start in range(len(data)):
        if not data[start]:
            continue
        data[start] = 0
        queue = deque([start])
        rows, count, touched = {}, 0, False
        while queue:
            index = queue.popleft()
            x, y = index % width, index // width
            count += 1
            touched |= x < edge_guard or y < edge_guard or x >= width - edge_guard or y >= height - edge_guard
            a, b = rows.get(y, (x, x))
            rows[y] = (min(a, x), max(b, x))
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    neighbor = ny * width + nx
                    if data[neighbor]:
                        data[neighbor] = 0
                        queue.append(neighbor)
        if count > width * height * .025:
            outline = [(x, y) for y, ends in rows.items() for x in ends]
            components.append((count, touched, hull(outline)))
    components.sort(key=lambda c: c[0], reverse=True)
    if not components:
        raise ValueError("no_supported_card_boundary")
    if len(components) > 1:
        raise ValueError("multiple_card_sized_components")
    count, touched, outline = components[0]
    if touched:
        raise ValueError("clipped_card_or_tight_crop")
    original_hull = outline[:]
    while len(outline) > 4:
        index = min(range(len(outline)), key=lambda i: area([outline[i - 1], outline[i], outline[(i + 1) % len(outline)]]))
        outline.pop(index)
    if len(outline) != 4 or abs(area(outline) - area(original_hull)) > area(original_hull) * .04:
        raise ValueError("non_quadrilateral_or_incomplete_boundary")
    start = min(range(4), key=lambda i: sum(outline[i]))
    outline = outline[start:] + outline[:start]
    points = [[x * image.width / width, y * image.height / height] for x, y in outline]
    validate_corners(points, image.size)
    return points, {"version": VERSION, "method": "uniform-border-components-convex-quad",
                    "background": background, "foregroundAreaFraction": count / (width * height),
                    "scope": "contrast_separated_complete_quadrilaterals"}


def rectify(image, corners, size):
    validate_corners(corners, image.size)
    width, height = size
    destination = [[0, 0], [width, 0], [width, height], [0, height]]
    forward = homography(corners, destination)
    backward = homography(destination, corners)
    result = image.transform(tuple(size), Image.Transform.PERSPECTIVE, backward,
                             Image.Resampling.BICUBIC, fillcolor="white")
    return result, forward, backward


def intersection(subject, clip):
    """Convex polygon intersection for IoU/containment, continuous edge frame."""
    output = [list(p) for p in subject]
    signed = sum(clip[i][0] * clip[(i + 1) % len(clip)][1] -
                 clip[(i + 1) % len(clip)][0] * clip[i][1] for i in range(len(clip)))
    direction = 1 if signed >= 0 else -1
    for i, a in enumerate(clip):
        b = clip[(i + 1) % len(clip)]
        def distance(p):
            return direction * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]))
        source, output = output, []
        if not source:
            break
        previous = source[-1]
        for current in source:
            before, after = distance(previous), distance(current)
            if (before >= 0) != (after >= 0):
                fraction = before / (before - after)
                output.append([previous[j] + fraction * (current[j] - previous[j]) for j in (0, 1)])
            if after >= 0:
                output.append(current)
            previous = current
    return output


def polygon_iou(a, b):
    overlap = area(intersection(a, b))
    union = area(a) + area(b) - overlap
    return overlap / union if union else 0


def synthetic_landmark_clusters(image, landmarks):
    """Reject multiple sizable blobs; ignore isolated interpolation-color halos."""
    small = image.convert("RGB")
    small.thumbnail((400, 400))
    colors = list(small.get_flattened_data())
    width, height = small.size
    result = []
    for landmark in landmarks:
        target = landmark["color"]
        low, high = min(target), max(target)
        direction = [(v - low) / max(1, high - low) for v in target]
        mask = bytearray()
        for color in colors:
            minimum, maximum = min(color), max(color)
            chroma = maximum - minimum
            match = chroma >= 6 and max(abs((v - minimum) / chroma - t)
                                      for v, t in zip(color, direction)) < .18
            mask.append(1 if match else 0)
        components = []
        for seed in range(len(mask)):
            if not mask[seed]:
                continue
            queue, points = deque([seed]), []
            mask[seed] = 0
            while queue:
                index = queue.popleft()
                x, y = index % width, index // width
                points.append((x, y))
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < width and 0 <= ny < height and mask[ny * width + nx]:
                        mask[ny * width + nx] = 0
                        queue.append(ny * width + nx)
            if len(points) >= 5:
                components.append(points)
        components.sort(key=len, reverse=True)
        if not components or len(components[0]) > width * height * .01:
            raise ValueError("missing_or_oversized_landmark_cluster")
        if len(components) > 1 and len(components[1]) >= len(components[0]) * .3:
            raise ValueError("ambiguous_landmark_clusters")
        points = components[0]
        result.append([(sum(p[0] for p in points) / len(points) + .5) * image.width / width,
                       (sum(p[1] for p in points) / len(points) + .5) * image.height / height])
    validate_corners(result, image.size)
    return result
