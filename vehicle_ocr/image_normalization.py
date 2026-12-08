"""Reusable, field-independent card image normalization. No manual geometry inputs."""
import argparse
from dataclasses import asdict, dataclass
import hashlib
import io
import json
import math
import os
from pathlib import Path
import statistics
import time

from PIL import Image, ImageDraw, ImageOps

from .document_geometry import (area, compose, detect_boundary, exif_transform, inverse,
                                project, rectify, rotation_transform, validate_corners)
from .errors import ServiceError
from .imaging import MAX_IMAGE, preprocess
from .label_evidence import canonical, observe

VERSION = "card-normalization/2"
ORIENTATION_PROFILE = {"languages": ["fas", "eng"], "psm": 11}
# Static printing only, matched globally. No field coordinates or values.
PRINTED_LABELS = {"USAGE", "SYSTEM", "TYPE", "YEAR", "CAPACITY", "FUEL", "COLOR",
                  "ENGINE", "CHASSIS", "BODY", "SERIAL", "OWNER", "NATIONALID", "VIN", "PLATE"}


@dataclass(frozen=True)
class NormalizationConfig:
    id: str = "provisional-canvas-8x5-v1"
    width: int = 1600
    height: int = 1000
    physical_aspect_ratio: float | None = None
    aspect_source: str = "unknown; output canvas only, not official card dimensions"

    def validate(self):
        if (type(self.width) is not int or type(self.height) is not int
                or not 256 <= self.width <= 2400 or not 256 <= self.height <= 2400
                or self.width * self.height > 4_000_000):
            raise ValueError("invalid_normalization_dimensions")
        if self.physical_aspect_ratio is not None:
            if (not isinstance(self.physical_aspect_ratio, (int, float))
                    or not math.isfinite(self.physical_aspect_ratio)
                    or not 1 <= self.physical_aspect_ratio <= 2.2 or not self.aspect_source):
                raise ValueError("invalid_physical_aspect_configuration")
            if abs(self.width / self.height / self.physical_aspect_ratio - 1) > .001:
                raise ValueError("canvas_and_configured_card_aspect_disagree")


def _png(image):
    output = io.BytesIO()
    image = image.copy()
    image.info.clear()
    image.save(output, "PNG")
    return output.getvalue()


def _distance_sample(image, background, point):
    """Bilinear samples at continuous pixel-edge coordinates."""
    x, y = point[0] - .5, point[1] - .5
    if not (0 <= x < image.width - 1 and 0 <= y < image.height - 1):
        return None
    i, j = math.floor(x), math.floor(y)
    dx, dy = x - i, y - j
    colors = [image.getpixel(p) for p in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1))]
    weights = [(1 - dx) * (1 - dy), dx * (1 - dy), (1 - dx) * dy, dx * dy]
    return max(abs(sum(c[k] * w for c, w in zip(colors, weights)) - background[k]) for k in range(3))


def _fit_line(points):
    """Orthogonal least squares, robustly trimmed; returns a*x+b*y=c."""
    def fit(sample):
        mx, my = (statistics.mean(p[k] for p in sample) for k in (0, 1))
        xx = sum((p[0] - mx) ** 2 for p in sample)
        yy = sum((p[1] - my) ** 2 for p in sample)
        xy = sum((p[0] - mx) * (p[1] - my) for p in sample)
        angle = .5 * math.atan2(2 * xy, xx - yy)
        a, b = -math.sin(angle), math.cos(angle)
        return a, b, a * mx + b * my
    line = fit(points)
    errors = [abs(line[0] * x + line[1] * y - line[2]) for x, y in points]
    limit = max(.75, statistics.median(errors) * 3)
    trimmed = [p for p, error in zip(points, errors) if error <= limit]
    if len(trimmed) < len(points) * .8:
        raise ValueError("boundary_edge_not_straight")
    line = fit(trimmed)
    rms = math.sqrt(statistics.mean((line[0] * x + line[1] * y - line[2]) ** 2 for x, y in trimmed))
    return line, rms


class BoundaryFailure(ValueError):
    def __init__(self, reason, candidates):
        super().__init__(reason)
        self.candidates = candidates


def card_boundary(image):
    """External edge path, or independently established tight rounded outline."""
    try:
        return _external_boundary(image)
    except ValueError as exc:
        from .tight_crop import assess_tight_outline
        points, tight = assess_tight_outline(image)
        candidates = [{"method": "external_background_quad", "status": "rejected", "reason": str(exc)}, tight]
        if points is not None:
            return points, {**tight, "candidates": candidates}
        raise BoundaryFailure(str(exc), candidates) from None


def _external_boundary(image):
    """Existing conservative components, followed by observed edge refinement.

    One visible background pixel is sufficient at this higher working resolution;
    no padding is added and no missing edge is reconstructed from image bounds.
    """
    corners, evidence = detect_boundary(image, max_size=1000, edge_guard=1)
    coverage = evidence["foregroundAreaFraction"] / (area(corners) / (image.width * image.height))
    if coverage < .85:
        raise ValueError("sparse_internal_print_is_not_card_boundary")
    evidence["quadForegroundCoverage"] = coverage
    background = evidence["background"]
    lines, residuals, supports = [], [], []
    radius = max(6, math.ceil(max(image.size) / 600 * 4))
    for a, b in zip(corners, corners[1:] + corners[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        normal = [-dy / length, dx / length]
        points = []
        for i in range(60):
            fraction = .08 + .84 * i / 59
            anchor = [a[k] + (b[k] - a[k]) * fraction for k in (0, 1)]
            samples = []
            for step in range(-radius * 2, radius * 2 + 1):
                offset = step / 2
                p = [anchor[k] + normal[k] * offset for k in (0, 1)]
                distance = _distance_sample(image, background, p)
                if distance is not None:
                    samples.append((offset, distance))
            if len(samples) < 8:
                continue
            outside = statistics.median(v for _, v in samples[:3])
            inside = statistics.median(v for _, v in samples[-3:])
            if outside > 22 or inside - outside < 40:
                continue
            threshold = (inside + outside) / 2
            crossings = []
            for (s, u), (t, v) in zip(samples, samples[1:]):
                if u < threshold <= v:
                    crossings.append(s + (t - s) * (threshold - u) / (v - u))
            if crossings:
                offset = min(crossings, key=abs)
                points.append([anchor[k] + normal[k] * offset for k in (0, 1)])
        if len(points) < 48:
            raise ValueError("insufficient_external_edge_support")
        line, rms = _fit_line(points)
        if rms > max(1.2, max(image.size) / 1000):
            raise ValueError("boundary_edge_residual_too_large")
        lines.append(line)
        supports.append(len(points) / 60)
        residuals.append(rms)
    refined = []
    for previous, current in zip(lines[-1:] + lines[:-1], lines):
        a, b, c = previous
        d, e, f = current
        determinant = a * e - b * d
        if abs(determinant) < .1:
            raise ValueError("unsafe_boundary_intersection")
        refined.append([(c * e - b * f) / determinant, (a * f - c * d) / determinant])
    validate_corners(refined, image.size)
    if max(math.dist(a, b) for a, b in zip(corners, refined)) > radius * 2:
        raise ValueError("boundary_refinement_disagrees")
    return refined, {**evidence, "method": "contrast_components_observed_edge_lines",
                      "edgeSupport": supports, "edgeRmsPixels": residuals,
                      "cornerProvenance": "observed_external_edges_not_image_bounds",
                      "captureClass": "complete_external_outline"}


def orientation_probes(image, recognizer):
    """Global printed-label evidence only. No raw OCR survives this function."""
    probes = []
    english = {canonical(text) for text in PRINTED_LABELS}
    for angle in (0, 90, 180, 270):
        probe = ImageOps.autocontrast(image.rotate(angle, expand=True).convert("L"))
        recognition = recognizer.recognize_region(_png(probe), ORIENTATION_PROFILE)
        observed = {item["field"] for item in observe(recognition)}
        # Use a common key namespace so bilingual duplicates do not inflate votes.
        aliases = dict(zip(("USAGE", "SYSTEM", "TYPE", "YEAR", "CAPACITY", "FUEL", "COLOR",
                            "ENGINE", "CHASSIS", "BODY", "SERIAL", "OWNER", "NATIONALID", "VIN", "PLATE"),
                           ("usage", "system", "type", "model_year", "capacity", "fuel_type", "color",
                            "engine_number", "chassis_number", "body_number", "serial_number",
                            "owner_name", "national_id", "vin", "plate")))
        for token in recognition.get("tokens", []):
            key = canonical(token["text"])
            if key in english:
                observed.add(aliases[key.upper()])
        probes.append({"degreesCCW": angle, "distinctStaticLabels": len(observed)})
    return probes


def reading_orientation(image, recognizer):
    probes = orientation_probes(image, recognizer)
    ranked = sorted(probes, key=lambda row: row["distinctStaticLabels"], reverse=True)
    if ranked[0]["distinctStaticLabels"] < 3 or ranked[0]["distinctStaticLabels"] - ranked[1]["distinctStaticLabels"] < 2:
        raise ValueError("reading_orientation_ambiguous")
    return ranked[0]["degreesCCW"], {"method": "global_static_printed_label_votes",
                                    "profile": ORIENTATION_PROFILE, "probes": probes,
                                    "scope": "orientation_evidence_not_template_identity"}


def _projective_severity(corners):
    lengths = [math.dist(corners[i], corners[(i + 1) % 4]) for i in range(4)]
    parallel = max(abs(lengths[0] / lengths[2] - 1), abs(lengths[1] / lengths[3] - 1))
    cosines = []
    for i in range(4):
        a = [corners[i - 1][k] - corners[i][k] for k in (0, 1)]
        b = [corners[(i + 1) % 4][k] - corners[i][k] for k in (0, 1)]
        cosines.append(abs(sum(x * y for x, y in zip(a, b)) / math.hypot(*a) / math.hypot(*b)))
    return max(parallel, *cosines)


def normalize(data: bytes, recognizer, config: NormalizationConfig | None = None):
    """Return (PNG bytes or None, versioned result, debug images).

    This is the single reference/operational entry point. It deliberately has no
    field/ROI/template-registry input and never accepts a manual geometric hint.
    """
    started = time.perf_counter()
    config = config or NormalizationConfig()
    result = {"version": VERSION, "status": "rejected", "sourceSha256": hashlib.sha256(data).hexdigest(),
              "configuration": asdict(config), "coordinateConvention": "continuous_pixel_edges",
              "transforms": {}, "normalizedSha256": None, "businessAcceptance": "not_performed"}
    stages = {}
    try:
        config.validate()
        media = "image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
        canonical_bytes, metadata = preprocess(data, media)
        corrected = Image.open(io.BytesIO(canonical_bytes)).convert("RGB")
        with Image.open(io.BytesIO(data)) as decoded:
            original = decoded.convert("RGB")
        stages["01-original.png"] = original
        exif = exif_transform(metadata["exifOrientation"], *metadata["sourceSize"])
        result.update(sourceSize=metadata["sourceSize"], exifOrientation=metadata["exifOrientation"])
        result["transforms"]["originalToExifCorrected"] = exif
        corners, boundary = card_boundary(corrected)
        result["boundary"] = boundary
        result["originalCorners"] = [project(inverse(exif), p) for p in corners]
        outline = original.copy()
        ImageDraw.Draw(outline).line([tuple(p) for p in result["originalCorners"] + result["originalCorners"][:1]],
                                    fill="red", width=3)
        stages["02-card-boundary.png"] = outline
        lengths = [math.dist(corners[i], corners[(i + 1) % 4]) for i in range(4)]
        natural = [(lengths[0] + lengths[2]) / 2, (lengths[1] + lengths[3]) / 2]
        scale = min(1600 / max(natural), 1)
        plane_size = [max(64, round(v * scale)) for v in natural]
        plane, forward, _ = rectify(corrected, corners, plane_size)
        stages["03-perspective-probe.png"] = plane
        angle, evidence = reading_orientation(plane, recognizer)
        result["orientation"] = {"degreesCCW": angle, **evidence}
        oriented = plane.rotate(angle, expand=True)
        stages["04-oriented-probe.png"] = oriented
        rotate = rotation_transform(angle, plane.size)
        oriented_size = natural[::-1] if angle % 180 else natural
        ratio = oriented_size[0] / oriented_size[1]
        severity = _projective_severity(corners)
        result["geometry"] = {"observedEdgeAspectRatio": ratio, "projectiveSeverity": severity}
        if ratio < 1:
            raise ValueError("unsupported_portrait_card_geometry")
        if config.physical_aspect_ratio is None:
            # Unknown metric shape: do NOT force a perspective quad to a guessed
            # physical ratio. Only almost-similarity captures may be fitted.
            if severity > .025:
                raise ValueError("physical_aspect_unknown_for_perspective")
            fitted_scale = min(config.width / oriented_size[0], config.height / oriented_size[1])
            card_size = [round(v * fitted_scale) for v in oriented_size]
            padding = [(config.width - card_size[0]) // 2, (config.height - card_size[1]) // 2]
            if card_size[0] * card_size[1] / (config.width * config.height) < .96:
                raise ValueError("unverified_aspect_outside_provisional_canvas")
            result["aspectPolicy"] = "preserve_observed_near_rectangular_shape_isotropic_fit"
        else:
            if severity < .025 and abs(ratio / config.physical_aspect_ratio - 1) > .025:
                raise ValueError("configured_aspect_disagrees_with_frontal_boundary")
            if severity > .5 or abs(math.log(ratio / config.physical_aspect_ratio)) > .4:
                raise ValueError("excessive_projective_distortion")
            card_size, padding = [config.width, config.height], [0, 0]
            result["aspectPolicy"] = "metric_rectification_using_explicit_known_layout_ratio"
        fit = [card_size[0] / oriented.width, 0, padding[0],
               0, card_size[1] / oriented.height, padding[1], 0, 0]
        corrected_to_output = compose(forward, rotate, fit)
        total = compose(exif, corrected_to_output)
        backward = inverse(total)
        # Single final resampling from decoded source, never from probe images.
        normalized = corrected.transform((config.width, config.height), Image.Transform.PERSPECTIVE,
                                         inverse(corrected_to_output), Image.Resampling.BICUBIC,
                                         fillcolor="white")
        if any(padding):
            # Outside-card pixels must be intentional white canvas, not source margins.
            mask = Image.new("L", normalized.size, 0)
            ImageDraw.Draw(mask).rectangle((padding[0], padding[1], padding[0] + card_size[0] - 1,
                                           padding[1] + card_size[1] - 1), fill=255)
            normalized = Image.composite(normalized, Image.new("RGB", normalized.size, "white"), mask)
        output = _png(normalized)
        stages["05-normalized.png"] = normalized
        result.update(status="normalized", normalizedSha256=hashlib.sha256(output).hexdigest(),
                      outputSize=[config.width, config.height],
                      cardBox=[padding[0], padding[1], padding[0] + card_size[0], padding[1] + card_size[1]])
        result["transforms"].update(originalToNormalized=total, normalizedToOriginal=backward)
        result["seconds"] = time.perf_counter() - started
        return output, result, stages
    except BoundaryFailure as exc:
        result["reason"] = str(exc)
        result["boundaryCandidates"] = exc.candidates
    except ServiceError as exc:
        result["reason"] = exc.code
    except ValueError as exc:
        result["reason"] = str(exc)
    result["seconds"] = time.perf_counter() - started
    return None, result, stages


def private_directory(path):
    path = Path(path)
    if path.exists():
        raise ValueError("Refusing to overwrite normalization artifacts")
    if os.name == "nt":
        from .windows import create_private_directory, check_private
        create_private_directory(path)
        check_private(path)
    else:
        path.mkdir(mode=0o700)
    return path


def save_normalization(path, data, output, result, stages):
    path = private_directory(path)
    (path / ("original.png" if data.startswith(b"\x89PNG") else "original.jpg")).write_bytes(data)
    for name, image in stages.items():
        (path / name).write_bytes(_png(image))
    if output is not None:
        (path / "normalized.png").write_bytes(output)
    comparison = Image.new("RGB", (1000, 440), "white")
    draw = ImageDraw.Draw(comparison)
    for index, (title, image) in enumerate((
            ("Original (EXIF display may differ)", stages.get("01-original.png")),
            ("Normalized" if output else "REJECTED: " + result["reason"], stages.get("05-normalized.png")))):
        draw.text((index * 500 + 10, 10), title, fill="black")
        if image is not None:
            thumb = image.copy()
            thumb.thumbnail((480, 390))
            comparison.paste(thumb, (index * 500 + 10, 40))
    (path / "comparison.png").write_bytes(_png(comparison))
    (path / "normalization.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, help="One explicit approved image; never scans folders")
    parser.add_argument("--output", required=True, help="Fresh private output folder; outside Git for real images")
    parser.add_argument("--config", help="NormalizationConfig JSON; no corners, poses, ROIs or values")
    args = parser.parse_args()
    if Path(args.image).stat().st_size > MAX_IMAGE:
        raise ValueError("image_too_large")
    from .ocr import Tesseract
    config = NormalizationConfig(**json.loads(Path(args.config).read_text(encoding="utf-8"))) if args.config else None
    data = Path(args.image).read_bytes()
    output, result, stages = normalize(data, Tesseract(), config)
    save_normalization(args.output, data, output, result, stages)
    print(json.dumps({"status": result["status"], "reason": result.get("reason"),
                      "normalizedPath": str(Path(args.output) / "normalized.png") if output else None,
                      "outputSize": result.get("outputSize")}))
    return 0 if output else 2


if __name__ == "__main__":
    raise SystemExit(main())
