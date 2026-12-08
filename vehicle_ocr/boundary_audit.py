"""Local boundary-candidate diagnostics. Real images/artifacts must remain private."""
import argparse
import io
import json
import math
from pathlib import Path
import statistics
import textwrap

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .image_normalization import (NormalizationConfig, normalize, orientation_probes,
                                  save_normalization, _png)
from .imaging import MAX_IMAGE
from .document_geometry import project


def _perimeter_candidates(image):
    gray = image.convert("L").filter(ImageFilter.GaussianBlur(.8))
    width, height = image.size
    pixels = gray.load()
    xlo, xhi = round(width * .08), round(width * .92)
    ylo, yhi = round(height * .08), round(height * .92)
    vertical = []
    for x in range(1, width - 1):
        samples = [abs(pixels[x + 1, y] - pixels[x - 1, y]) for y in range(ylo, yhi)]
        vertical.append({"coordinate": x, "meanGradient": statistics.mean(samples),
                         "support": sum(v >= 14 for v in samples) / len(samples)})
    horizontal = []
    for y in range(1, height - 1):
        samples = [abs(pixels[x, y + 1] - pixels[x, y - 1]) for x in range(xlo, xhi)]
        horizontal.append({"coordinate": y, "meanGradient": statistics.mean(samples),
                           "support": sum(v >= 14 for v in samples) / len(samples)})
    result = {}
    for side, profile, low, high, size in (
            ("left", vertical, 1, width * .12, width),
            ("right", vertical, width * .88, width - 1, width),
            ("top", horizontal, 1, height * .12, height),
            ("bottom", horizontal, height * .88, height - 1, height)):
        ranked = sorted((p for p in profile if low <= p["coordinate"] <= high),
                        key=lambda p: p["support"] + p["meanGradient"] / 255, reverse=True)
        chosen = []
        for peak in ranked:
            if all(abs(peak["coordinate"] - other["coordinate"]) >= 5 for other in chosen):
                peak = dict(peak)
                peak["frameDistancePixels"] = min(peak["coordinate"], size - peak["coordinate"])
                peak["reason"] = ("insufficient_continuous_edge_support" if peak["support"] < .8
                                  else "gradient_line_only_physical_material_edge_unverified")
                chosen.append(peak)
                if len(chosen) == 3:
                    break
        result[side] = chosen
    return result, horizontal, vertical


def _border_signals(image):
    gray = image.convert("L")
    width, height = image.size
    sides = {"top": [gray.getpixel((x, 0)) for x in range(width)],
             "right": [gray.getpixel((width - 1, y)) for y in range(height)],
             "bottom": [gray.getpixel((x, height - 1)) for x in range(width)],
             "left": [gray.getpixel((0, y)) for y in range(height)]}
    result = {}
    for side, values in sides.items():
        runs, start = [], None
        for index, value in enumerate(values + [255]):
            if value < 80 and start is None:
                start = index
            elif value >= 80 and start is not None:
                if index - start >= 3:
                    runs.append([start, index])
                start = None
        result[side] = {"darkPixelFraction": sum(v < 80 for v in values) / len(values),
                        "darkRunsAtLeast3Pixels": runs}
    return {"signals": result,
            "interpretation": "Dark detail contacts file edges; may be print/artwork/shadow, not proof of clipping.",
            "absenceOfDarkContactProvesCompleteness": False}


def _slanted_proposal(image):
    """Diagnostic bounded line search, not an automatic physical-edge decision."""
    gray = image.convert("L").filter(ImageFilter.GaussianBlur(.8))
    width, height = image.size
    pixels = gray.load()
    lines = {}
    for side in ("left", "right", "top", "bottom"):
        horizontal = side in {"top", "bottom"}
        axis_size, other_size = (height, width) if horizontal else (width, height)
        lo, hi = (1, round(axis_size * .12)) if side in {"left", "top"} else (round(axis_size * .88), axis_size - 2)
        best = None
        for angle_step in range(-12, 13):
            slope = math.tan(math.radians(angle_step / 2))
            for offset in range(lo, hi + 1, 2):
                samples = []
                for i in range(80):
                    along = other_size * (.08 + .84 * i / 79)
                    across = offset + slope * (along - other_size / 2)
                    x, y = (round(along), round(across)) if horizontal else (round(across), round(along))
                    if 1 <= x < width - 1 and 1 <= y < height - 1:
                        samples.append(abs(pixels[x, y + 1] - pixels[x, y - 1]) if horizontal
                                       else abs(pixels[x + 1, y] - pixels[x - 1, y]))
                support = sum(v >= 14 for v in samples) / 80
                mean = sum(samples) / 80
                score = support + mean / 255
                if best is None or score > best["score"]:
                    best = {"score": score, "support": support, "meanGradient": mean,
                            "validSampleFraction": len(samples) / 80,
                            "slope": slope, "angleDegrees": angle_step / 2, "centerOffsetPixels": offset}
        if horizontal:
            best["line"] = [-best["slope"], 1, best["centerOffsetPixels"] - best["slope"] * width / 2]
        else:
            best["line"] = [1, -best["slope"], best["centerOffsetPixels"] - best["slope"] * height / 2]
        lines[side] = best
    points = []
    for first, second in (("left", "top"), ("right", "top"), ("right", "bottom"), ("left", "bottom")):
        a, b, c = lines[first]["line"]
        d, e, f = lines[second]["line"]
        denominator = a * e - b * d
        points.append([(c * e - b * f) / denominator, (a * f - c * d) / denominator])
    outside = any(not (0 <= x <= width and 0 <= y <= height) for x, y in points)
    return {"id": "bounded_slanted_perimeter_line_quad", "status": "diagnostic_only_not_certified",
            "corners": points, "perSide": lines, "extendsOutsideImage": outside,
            "reason": "candidate_intersections_outside_capture" if outside else
                      "one_or_more_sides_lack_continuous_gradient_support"
                      if min(v["support"] for v in lines.values()) < .8 else
                      "printed_line_vs_physical_card_edge_not_disambiguated"}


def diagnose(data, recognizer, config=None):
    output, result, stages = normalize(data, recognizer, config)
    if "01-original.png" not in stages:
        return output, result, stages, {}
    with Image.open(io.BytesIO(data)) as decoded:
        image = ImageOps.exif_transpose(decoded).convert("RGB")
    width, height = image.size
    if min(image.size) < 64:
        return output, result, stages, {}
    probes = orientation_probes(image, recognizer)
    ranked = sorted(probes, key=lambda p: p["distinctStaticLabels"], reverse=True)
    admitted = ranked[0]["distinctStaticLabels"] >= 3 and ranked[0]["distinctStaticLabels"] - ranked[1]["distinctStaticLabels"] >= 2
    peaks, horizontal, vertical = _perimeter_candidates(image)
    frame = [[0, 0], [width, 0], [width, height], [0, height]]
    tight = next((p for p in result.get("boundaryCandidates", [])
                  if p.get("method") == "four_observed_rounded_corner_extrema"), result.get("boundary", {}))
    frame_supported = (tight.get("status") == "established" and
                       max(tight.get("frameInsets", [width])) <= .75)
    candidates = list(result.get("boundaryCandidates", result.get("boundary", {}).get("candidates", [])))
    if result["status"] == "normalized":
        candidates.append({"id": "selected_physical_outline", "method": result["boundary"]["method"],
                           "status": "established", "reason": None,
                           "corners": [project(result["transforms"]["originalToExifCorrected"], p)
                                       for p in result["originalCorners"]]})
    candidates.append({"id": "image_frame", "corners": frame,
                       "status": "supported_by_observed_corner_extrema" if frame_supported else "rejected",
                       "reason": None if frame_supported else "file_rectangle_completeness_unproven",
                       "specificMissingEvidence": [] if frame_supported else [
                           tight.get("reason", "closed_physical_outline_not_verified"),
                           "no_independent_complete_crop_provenance",
                           "aspect_and_readable_labels_do_not_prove_full_extent"]})
    rectangle = None
    if all(peaks[s] for s in ("left", "top", "right", "bottom")):
        x0, y0, x1, y1 = [peaks[s][0]["coordinate"] for s in ("left", "top", "right", "bottom")]
        rectangle = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
        candidates.append({"id": "near_perimeter_gradient_rectangle", "corners": rectangle,
                           "status": "rejected_not_physical_boundary_evidence",
                           "reason": "one_or_more_sides_lack_continuous_gradient_support"
                           if min(peaks[s][0]["support"] for s in peaks) < .8
                           else "printed_rule_vs_physical_outline_not_disambiguated",
                           "perSide": {s: peaks[s][0] for s in peaks}})
    slanted = _slanted_proposal(image)
    candidates.append(slanted)
    audit = {"schemaVersion": "tight-crop-boundary-audit/1", "sourceSize": result["sourceSize"],
             "exifCorrectedSize": [width, height], "aspectRatio": width / height,
             "physicalAspectRatioVerified": False, "exifOrientation": result["exifOrientation"],
             "normalizationStatus": result["status"], "normalizationReason": result.get("reason"),
             "orientationDiagnostic": {"probes": probes, "bestHypothesisCCW": ranked[0]["degreesCCW"],
                                       "admissibleUnderUnchangedPolicy": admitted,
                                       "scope": "raw_frame_orientation_clue_not_boundary_or_completeness_proof"},
             "candidates": candidates, "perimeterLinePeaks": peaks,
             "borderContact": _border_signals(image),
             "missingContentConclusion": "geometric_outline_established_not_semantic_completeness"
             if result["status"] == "normalized" else
             "not_established; do not label ambiguity as proven completeness or proven clipping"}
    # All following images can contain sensitive pixels; save only privately for real cards.
    annotated = Image.new("RGB", (width, height + 130), "white")
    annotated.paste(image, (0, 0))
    draw = ImageDraw.Draw(annotated)
    draw.rectangle((0, 0, width - 1, height - 1), outline="blue", width=4)
    if rectangle:
        draw.line([tuple(p) for p in rectangle + rectangle[:1]], fill="orange", width=3)
    draw.line([tuple(p) for p in slanted["corners"] + slanted["corners"][:1]], fill="magenta", width=2)
    draw.text((10, height + 8), "BLUE: image bounds - completeness unproven unless four physical arcs establish it", fill="blue")
    draw.text((10, height + 30), "ORANGE: strongest nearby gradient lines - not certified physical edges", fill="darkorange")
    draw.text((10, height + 52), "Normalization: " + result["status"] + " / " + str(result.get("reason")), fill="black")
    draw.text((10, height + 74), "Review diagnostic.json: per-side support, corner evidence, frame contacts and orientation votes", fill="black")
    draw.text((10, height + 96), "MAGENTA: bounded +/-6 degree line proposal; not certified physical edges", fill="purple")
    artifacts = {"02-boundary-candidates.png": annotated,
                 "03-edge-map.png": image.convert("L").filter(ImageFilter.FIND_EDGES).convert("RGB")}
    corner_sheet = Image.new("RGB", (1000, 640), "white")
    corner_draw = ImageDraw.Draw(corner_sheet)
    crops = [(0, 0, width // 5, height // 4), (width * 4 // 5, 0, width, height // 4),
             (width * 4 // 5, height * 3 // 4, width, height), (0, height * 3 // 4, width // 5, height)]
    for index, box in enumerate(crops):
        x, y = index % 2 * 500, index // 2 * 320
        crop = image.crop(box)
        crop.thumbnail((480, 270))
        # Enlarge only this diagnostic view, never normalization input.
        crop = crop.resize((min(480, crop.width * 2), min(270, crop.height * 2)))
        corner_sheet.paste(crop, (x + 10, y + 30))
        corner_draw.text((x + 10, y + 8), ("TL", "TR", "BR", "BL")[index] + " source corner (not a certified physical corner)", fill="black")
    artifacts["04-corner-evidence.png"] = corner_sheet
    strips = Image.new("RGB", (1100, 500), "white")
    sd = ImageDraw.Draw(strips)
    for index, (name, box) in enumerate((
            ("TOP", (0, 0, width, max(10, height // 20))),
            ("BOTTOM", (0, height - max(10, height // 20), width, height)),
            ("LEFT rotated for display", (0, 0, max(10, width // 30), height)),
            ("RIGHT rotated for display", (width - max(10, width // 30), 0, width, height)))):
        crop = image.crop(box)
        if index >= 2:
            crop = crop.rotate(90, expand=True)
        crop.thumbnail((1080, 85))
        strips.paste(crop, (10, index * 120 + 28))
        sd.text((10, index * 120 + 8), name + " - examine detail contacting source edge; not proof of clipping", fill="black")
    artifacts["05-perimeter-evidence.png"] = strips
    chart = Image.new("RGB", (1100, 500), "white")
    cd = ImageDraw.Draw(chart)
    for index, (name, profile) in enumerate((("Horizontal edge support by y", horizontal), ("Vertical edge support by x", vertical))):
        top = index * 245 + 30
        cd.text((15, top - 22), name + " (fraction of central edge span with gradient >= 14)", fill="black")
        n = len(profile)
        points = [(15 + i / max(1, n - 1) * 1060, top + 190 - p["support"] * 180) for i, p in enumerate(profile)]
        cd.line(points, fill="black", width=1)
        cd.line((15, top + 46, 1075, top + 46), fill="red")  # .8 threshold
        cd.text((20, top + 50), "red: 0.8 continuous-support reference", fill="red")
    artifacts["06-edge-support-profiles.png"] = chart
    reasons = Image.new("RGB", (1100, 800), "white")
    rd = ImageDraw.Draw(reasons)
    lines = [f"Boundary audit - {width} x {height}; image aspect {width / height:.6f} (not verified physical aspect)",
             f"Reading orientation hypothesis: {ranked[0]['degreesCCW']} degrees CCW; unchanged-policy admissible: {admitted}",
             "Geometric outline established; semantic completeness not guaranteed." if result["status"] == "normalized" else
             "Completeness: not established. Rejected proposals are not proof that the actual card is incomplete.", ""]
    for candidate in candidates:
        lines += [candidate.get("id", candidate.get("method", "candidate")),
                  "Status: " + candidate["status"], "Reason: " + str(candidate.get("reason"))]
        lines += candidate.get("specificMissingEvidence", [])
        if candidate.get("perSide"):
            lines += ["Side support: " + ", ".join(f"{side}={v['support']:.3f}" for side, v in candidate["perSide"].items())]
        lines += [""]
    row = 10
    for line in lines:
        for wrapped in textwrap.wrap(line, width=145) or [""]:
            rd.text((12, row), wrapped, fill="black")
            row += 17
    artifacts["07-candidate-rejection-reasons.png"] = reasons
    return output, result, stages, (audit, artifacts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--config")
    args = parser.parse_args()
    if Path(args.image).stat().st_size > MAX_IMAGE:
        raise ValueError("image_too_large")
    from .ocr import Tesseract
    config = NormalizationConfig(**json.loads(Path(args.config).read_text(encoding="utf-8"))) if args.config else None
    data = Path(args.image).read_bytes()
    output, result, stages, diagnosis = diagnose(data, Tesseract(), config)
    save_normalization(args.output, data, output, result, stages)
    if not diagnosis:
        print(json.dumps({"status": result["status"], "reason": result.get("reason")}))
        return
    audit, artifacts = diagnosis
    root = Path(args.output)
    for name, image in artifacts.items():
        (root / name).write_bytes(_png(image))
    (root / "diagnostic.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    (root / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>PRIVATE boundary diagnostics</title>'
        '<h1>PRIVATE - do not commit, upload or share screenshots</h1>'
        '<p>Blue frame and orange gradient proposals are NOT automatically complete cards.</p>'
        + "".join(f'<h2>{name}</h2><img style="max-width:100%" src="{name}">' for name in artifacts)
        + '<p>See diagnostic.json for reasons; no field ROIs are defined.</p>', encoding="utf-8")
    tight = next((c for c in audit["candidates"] if c.get("method") == "four_observed_rounded_corner_extrema"), {})
    print(json.dumps({"status": result["status"], "reason": result.get("reason"),
                      "size": audit["exifCorrectedSize"], "aspectRatio": audit["aspectRatio"],
                      "orientation": audit["orientationDiagnostic"], "tightCandidateReason": tight.get("reason"),
                      "cornerPatchNoise": tight.get("cornerPatchNoise"),
                      "cornerBackgroundDisagreement": tight.get("cornerBackgroundDisagreement"),
                      "strongestPerimeterLines": {s: p[0] for s, p in audit["perimeterLinePeaks"].items()},
                      "slantedCandidate": next(c for c in audit["candidates"] if c.get("id") == "bounded_slanted_perimeter_line_quad"),
                      "darkBorderContactFraction": {s: v["darkPixelFraction"] for s, v in audit["borderContact"]["signals"].items()},
                      "normalizedPath": str(root / "normalized.png") if output else None}))


if __name__ == "__main__":
    main()
