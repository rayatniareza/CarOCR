"""Observed tight rounded outlines, not an unconditional image-bounds fallback."""
import math
import statistics

from PIL import ImageStat

from .document_geometry import validate_corners


def _solve3(matrix, values):
    rows = [list(row) + [value] for row, value in zip(matrix, values)]
    for column in range(3):
        pivot = max(range(column, 3), key=lambda r: abs(rows[r][column]))
        if abs(rows[pivot][column]) < 1e-8:
            raise ValueError("insufficient_corner_curvature")
        rows[column], rows[pivot] = rows[pivot], rows[column]
        divisor = rows[column][column]
        rows[column] = [v / divisor for v in rows[column]]
        for r in range(3):
            if r != column:
                multiplier = rows[r][column]
                rows[r] = [v - multiplier * p for v, p in zip(rows[r], rows[column])]
    return [row[3] for row in rows]


def _circle(points):
    # Least squares x*x+y*y = a*x+b*y+c; observed arc must span both axes.
    rows = [[x, y, 1] for x, y in points]
    target = [x * x + y * y for x, y in points]
    matrix = [[sum(row[i] * row[j] for row in rows) for j in range(3)] for i in range(3)]
    values = [sum(row[i] * t for row, t in zip(rows, target)) for i in range(3)]
    a, b, c = _solve3(matrix, values)
    cx, cy = a / 2, b / 2
    squared = c + cx * cx + cy * cy
    if squared <= 0:
        raise ValueError("invalid_corner_circle")
    radius = math.sqrt(squared)
    errors = [abs(math.hypot(x - cx, y - cy) - radius) for x, y in points]
    return cx, cy, radius, math.sqrt(statistics.mean(v * v for v in errors))


def assess_tight_outline(image):
    """Assess four observable rounded corners, even when straight sides fill frame.

    Bounded axis-aligned/near-frontal model. Extrapolated circle extrema must be
    inside the capture, mutually consistent and near its sides. A clipped arc is
    never repaired by extending the source or adding a fabricated background.
    Returns diagnostics even when rejected; no OCR or field information.
    """
    image = image.convert("RGB")
    width, height = image.size
    if min(image.size) < 64:
        return None, {"method": "four_observed_rounded_corner_extrema", "status": "rejected",
                      "reason": "image_too_small_for_corner_evidence", "corners": []}
    extent = max(12, round(min(image.size) * .18))
    boxes = [(0, 0, 3, 3), (width - 3, 0, width, 3),
             (width - 3, height - 3, width, height), (0, height - 3, 3, height)]
    stats = [ImageStat.Stat(image.crop(box)) for box in boxes]
    means = [stat.mean for stat in stats]
    noise = [max(stat.stddev) for stat in stats]
    disagreement = max(max(abs(a[c] - b[c]) for c in range(3)) for a in means for b in means)
    evidence = {"method": "four_observed_rounded_corner_extrema",
                "status": "rejected", "cornerPatchNoise": noise,
                "cornerBackgroundDisagreement": disagreement,
                "corners": [], "scope": "near_frontal_rounded_physical_outline_only"}
    if max(noise) > 10 or disagreement > 18:
        evidence["reason"] = "corner_background_not_independently_established"
        return None, evidence
    background = [statistics.median(m[c] for m in means) for c in range(3)]

    def contrast(x, y):
        return max(abs(v - b) for v, b in zip(image.getpixel((x, y)), background))

    interior = [contrast(round(width * x / 10), round(height * y / 10))
                for x in range(2, 9) for y in range(2, 9)]
    level = statistics.median(interior)
    if level < 70:
        evidence["reason"] = "insufficient_independent_outline_contrast"
        return None, evidence
    threshold = level / 2
    evidence["contrastThreshold"] = threshold
    extrema, radii = [], []
    for index in range(4):
        right, bottom = index in (1, 2), index in (2, 3)
        def distance(x, y):
            return contrast(width - 1 - x if right else x, height - 1 - y if bottom else y)
        points = []
        for y in range(2, min(extent, height - 1)):
            crossing = next((x for x in range(1, min(extent - 2, width - 2))
                             if distance(x, y) >= threshold and distance(x + 1, y) >= threshold
                             and distance(x + 2, y) >= threshold), None)
            if crossing is None or crossing < 2:
                continue
            before, after = distance(crossing - 1, y), distance(crossing, y)
            if before >= threshold or after <= before:
                continue
            x = crossing - .5 + (threshold - before) / (after - before)
            points.append([x, y + .5])
        record = {"index": index, "arcPoints": len(points)}
        evidence["corners"].append(record)
        if len(points) < 8:
            record["reason"] = evidence["reason"] = "complete_corner_arc_not_observed"
            return None, evidence
        try:
            cx, cy, radius, rms = _circle(points)
        except ValueError as exc:
            record["reason"] = evidence["reason"] = str(exc)
            return None, evidence
        xmin, ymin = cx - radius, cy - radius
        record.update(centerLocal=[cx, cy], radius=radius, rmsPixels=rms,
                      inferredEdgeInsets=[xmin, ymin])
        spread = [max(p[k] for p in points) - min(p[k] for p in points) for k in (0, 1)]
        if not (8 <= radius <= extent and min(spread) >= radius * .35 and rms <= .7):
            record["reason"] = evidence["reason"] = "corner_arc_not_a_supported_physical_outline"
            return None, evidence
        if min(xmin, ymin) < -.75:
            record["reason"] = evidence["reason"] = "rounded_outline_extends_outside_capture"
            return None, evidence
        if max(xmin, ymin) > min(image.size) * .02:
            record["reason"] = evidence["reason"] = "outline_not_tightly_framed"
            return None, evidence
        extrema.append((xmin, ymin))
        radii.append(radius)
    if max(radii) / min(radii) > 1.15:
        evidence["reason"] = "inconsistent_corner_radii"
        return None, evidence
    # Opposite corners must independently agree about each side's position.
    pairs = [(extrema[0][0], extrema[3][0]), (extrema[0][1], extrema[1][1]),
             (extrema[1][0], extrema[2][0]), (extrema[2][1], extrema[3][1])]
    if any(abs(a - b) > 1.5 for a, b in pairs):
        evidence["reason"] = "tight_outline_axis_alignment_unproven"
        return None, evidence
    insets = [max(0, statistics.mean(pair)) for pair in pairs]
    left, top, right, bottom = insets
    bounds = [left, top, width - right, height - bottom]
    points = [[bounds[0], bounds[1]], [bounds[2], bounds[1]],
              [bounds[2], bounds[3]], [bounds[0], bounds[3]]]
    # Verify continuous solid material immediately inside all four straight sides.
    supports = []
    for side in range(4):
        samples = []
        for i in range(50):
            f = .2 + .6 * i / 49
            x = bounds[0] + (bounds[2] - bounds[0]) * f
            y = bounds[1] + (bounds[3] - bounds[1]) * f
            p = [(x, bounds[1] + 2), (bounds[2] - 2, y),
                 (x, bounds[3] - 2), (bounds[0] + 2, y)][side]
            samples.append(contrast(round(p[0]), round(p[1])) >= threshold)
        supports.append(sum(samples) / len(samples))
    if min(supports) < .9:
        evidence["reason"] = "straight_side_material_continuity_unproven"
        return None, evidence
    validate_corners(points, image.size)
    evidence.update(status="established", reason=None,
                    sideMaterialSupport=supports, frameInsets=insets,
                    cornerProvenance="four_observed_arcs_with_in_frame_consistent_extrema",
                    captureClass="complete_tight_rounded_outline",
                    subpixelEdgeUncertaintyPixels=.75)
    return points, evidence
