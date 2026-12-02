"""Local, opt-in geometry diagnostics; never accepts business field values."""
import argparse
import hashlib
import io
import json
import math
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .document_geometry import (compose, detect_boundary, exif_transform, inverse,
                                project, rectify, rotation_transform)
from .extraction import detect_template, png_bytes
from .geometry import color_landmarks, pixels, region_tokens
from .imaging import preprocess
from .label_evidence import observe
from .ocr import Tesseract
from .store import Store
from .templates import TemplateRegistry, label_key, _region
from .validation import ALL_FIELDS

VERSION = "localization-audit/1"
FIXED_PROFILE = {"languages": ["fas", "eng"], "psm": 6}
STAGES = ("01-original.png", "02-card-boundary.png", "03-perspective-corrected.png",
          "04-orientation-corrected.png", "05-template-aligned.png", "06-field-roi-overlay.png")


def _read(recognizer, image, profile=None):
    return recognizer.recognize_region(png_bytes(image), profile or FIXED_PROFILE)


def orientation(image, registry, recognizer):
    angles = set()
    for template in registry.templates:
        if template["alignment"]["kind"] != "color_fiducials":
            continue
        try:
            points = color_landmarks(image, template["alignment"]["landmarks"])
        except ValueError:
            continue
        dx, dy = points[1][0] - points[0][0], points[1][1] - points[0][1]
        measured = math.degrees(math.atan2(dy, dx)) % 360
        angle = (round(measured / 90) * 90) % 360
        residual = abs((measured - angle + 180) % 360 - 180)
        if residual < 12:
            angles.add(angle)
    if len(angles) == 1:
        return angles.pop(), {"method": "registered-synthetic-landmark-direction", "status": "established"}
    if len(angles) > 1:
        raise ValueError("ambiguous_orientation_landmarks")
    probes = []
    for angle in (0, 90, 180, 270):
        recognition = _read(recognizer, ImageOps.autocontrast(image.rotate(angle, expand=True).convert("L")))
        labels = observe(recognition)
        probes.append({"angle": angle, "fieldKeys": sorted({x["field"] for x in labels}), "recognition": recognition})
    ranked = sorted(probes, key=lambda x: len(x["fieldKeys"]), reverse=True)
    if len(ranked[0]["fieldKeys"]) < 2 or len(ranked[0]["fieldKeys"]) - len(ranked[1]["fieldKeys"]) < 2:
        raise ValueError("orientation_not_uniquely_established")
    return ranked[0]["angle"], {"method": "known-label-orientation-hypothesis",
                               "status": "provisional_not_template_identity", "probes": probes}


def localize_fields(template, recognition, size, template_to_original, strong_registration):
    results = {}
    labels = {label_key(spec["label"]): key for key, spec in template["fields"].items() if spec.get("label")}
    for key, spec in template["fields"].items():
        if key not in ALL_FIELDS or not _region(spec["region"]):
            raise ValueError("Invalid manually registered value ROI")
        box = pixels(spec["region"], size)
        tokens = region_tokens(recognition, spec["labelRegion"], size) if spec.get("labelRegion") else []
        text = label_key(" ".join(t["text"] for t in tokens))
        observed_field = labels.get(text)
        contradictory = observed_field is not None and observed_field != key
        assigned = bool(strong_registration and not contradictory)
        x0, y0, x1, y1 = box
        results[key] = {"box": box, "normalizedRegion": spec["region"], "coordinateFrame": "template_pixels",
                        "originalPolygon": [project(template_to_original, p) for p in
                                            ((x0, y0), (x1, y0), (x1, y1), (x0, y1))],
                        "originalCoordinateFrame": "original_image_pixel_edges",
                        "assignment": "geometry_registered" if assigned else "withheld",
                        "labelEvidence": "contradictory" if contradictory else "supports" if observed_field == key
                                         else "unreadable_or_unresolved",
                        "reviewRequired": True, "acceptedValue": None}
    return results


def audit(data, registry, recognizer, manual=None):
    started = time.perf_counter()
    canonical, metadata = preprocess(data, "image/png" if data.startswith(b"\x89PNG") else "image/jpeg")
    corrected = Image.open(io.BytesIO(canonical)).convert("RGB")
    with Image.open(io.BytesIO(data)) as decoded:
        original = decoded.convert("RGB")
    exif = exif_transform(metadata["exifOrientation"], *metadata["sourceSize"])
    stages = {"01-original.png": original}
    result = {"version": VERSION, "status": "unregistered", "sourceSize": metadata["sourceSize"],
              "exifOrientation": metadata["exifOrientation"], "coordinateConvention": "continuous_pixel_edges",
              "transforms": {"originalToExifCorrected": exif}, "fields": {},
              "realCardAccuracy": None, "acceptedFields": {}, "businessAcceptance": "not_performed"}
    try:
        if manual:
            if not manual.get("annotationVerified") or manual.get("sourceSha256") != hashlib.sha256(data).hexdigest():
                raise ValueError("manual_annotation_unverified_or_source_hash_mismatch")
            source_corners = manual["corners"]
            corners = [project(exif, p) for p in source_corners]
            result["boundary"] = {"method": "explicit_manual_corners", "status": "manual_not_automatic"}
        else:
            corners, evidence = detect_boundary(corrected)
            source_corners = [project(inverse(exif), p) for p in corners]
            result["boundary"] = evidence
        result["originalCorners"] = source_corners
        boundary = original.copy()
        ImageDraw.Draw(boundary).line([tuple(p) for p in source_corners + [source_corners[0]]], fill="red", width=4)
        stages["02-card-boundary.png"] = boundary
        if manual:
            plane_size = manual["planeSize"]
        else:
            width = (math.dist(corners[0], corners[1]) + math.dist(corners[2], corners[3])) / 2
            height = (math.dist(corners[1], corners[2]) + math.dist(corners[3], corners[0])) / 2
            scale = min(1600 / max(width, height), 1.5)
            plane_size = [max(256, round(width * scale)), max(256, round(height * scale))]
        if (len(plane_size) != 2 or any(type(v) is not int or v < 64 or v > 2400 for v in plane_size)
                or plane_size[0] * plane_size[1] > 4_000_000):
            raise ValueError("Unsafe canonical plane dimensions")
        plane, card_forward, _ = rectify(corrected, corners, plane_size)
        stages["03-perspective-corrected.png"] = plane
        result["transforms"]["exifCorrectedToPerspectivePlane"] = card_forward
        angle, evidence = ((manual["orientationDegreesCCW"], {"method": "manual_orientation", "status": "manual"})
                           if manual else orientation(plane, registry, recognizer))
        if angle not in (0, 90, 180, 270):
            raise ValueError("Unsupported orientation")
        rotated = plane.rotate(angle, expand=True)
        rotate = rotation_transform(angle, plane.size)
        stages["04-orientation-corrected.png"] = rotated
        result["orientation"] = {"degreesCCW": angle, **evidence}
        result["transforms"]["planeToOriented"] = rotate
        if manual:
            fields = manual["fields"]
            template = {"id": manual.get("templateId", "manual-reference"),
                        "side": manual["side"], "fields": fields}
            aligned, registration = rotated, [1, 0, 0, 0, 1, 0, 0, 0]
            recognition = _read(recognizer, aligned)
            result["template"] = {"status": "manual_reference_only_not_automatic_identity",
                                  "id": template["id"], "side": template["side"]}
        else:
            diagnostic = _read(recognizer, rotated)
            matched, detection = detect_template(rotated, diagnostic, recognizer, registry, time.monotonic() + 60)
            result["template"] = detection
            if matched is None:
                raise ValueError("no_registered_reference_template")
            template, aligned, transform, recognition = matched
            if transform.get("preRotationDegreesCCW", 0):
                raise ValueError("orientation_not_independently_established")
            registration = transform["forward"]
        total = compose(exif, card_forward, rotate, registration)
        backward = inverse(total)
        result["transforms"].update(orientedToTemplate=registration, originalToTemplate=total,
                                     templateToOriginal=backward)
        result["templateSize"] = list(aligned.size)
        result["detectedSide"] = template["side"]
        stages["05-template-aligned.png"] = aligned
        fields = localize_fields(template, recognition, aligned.size, backward, True)
        overlay = aligned.copy()
        draw = ImageDraw.Draw(overlay)
        for key, field in fields.items():
            box = field["box"]
            draw.rectangle(box, outline="green" if field["assignment"] == "geometry_registered" else "orange", width=3)
            draw.text((box[0], max(0, box[1] - 14)), f"{key} {box}", fill="red")
            spec = template["fields"][key]
            if spec.get("labelRegion"):
                draw.rectangle(pixels(spec["labelRegion"], aligned.size), outline="blue", width=1)
        stages["06-field-roi-overlay.png"] = overlay
        result.update(status="localized", fields=fields,
                      registrationScope="manual_reference_only" if manual else "registered_template")
    except ValueError as exc:
        result["reason"] = str(exc)
    result["seconds"] = time.perf_counter() - started
    return result, stages


def save_debug(directory, result, stages):
    directory = Path(directory)
    # Private storage policy is shared with the existing local API.
    if directory.exists():
        raise ValueError("Refusing to overwrite an existing diagnostic directory")
    Store(directory)
    previous = stages["01-original.png"]
    status = {}
    for name in STAGES:
        if name in stages:
            image = stages[name]
            status[name] = "produced"
            previous = image
        else:
            image = previous.copy()
            draw = ImageDraw.Draw(image)
            draw.rectangle((0, 0, image.width, 40), fill="white")
            draw.text((8, 8), "NOT ESTABLISHED - see debug.json; no fabricated geometry", fill="red")
            status[name] = "unavailable_marked_passthrough"
        image.save(directory / name, "PNG")
    field_directory = directory / "fields"
    field_directory.mkdir(mode=0o700)
    if result["status"] == "localized":
        for key, field in result["fields"].items():
            if key not in ALL_FIELDS:
                raise ValueError("Unknown field filename")
            stages["05-template-aligned.png"].crop(field["box"]).save(field_directory / (key + ".png"), "PNG")
    result["debugStages"] = status
    (directory / "debug.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, help="Explicit approved local file; never scans a directory")
    parser.add_argument("--output", required=True, help="New private directory, outside Git for real images")
    parser.add_argument("--templates")
    parser.add_argument("--manual", help="Verified source-bound corner/field annotation JSON")
    args = parser.parse_args()
    data = Path(args.image).read_bytes()
    manual = json.loads(Path(args.manual).read_text(encoding="utf-8")) if args.manual else None
    result, stages = audit(data, TemplateRegistry(args.templates), Tesseract(), manual)
    save_debug(args.output, result, stages)
    print(json.dumps({"status": result["status"], "localizedFields": len(result["fields"]),
                      "reason": result.get("reason"), "output": args.output,
                      "realAccuracy": None, "acceptedBusinessValues": 0}))


if __name__ == "__main__":
    main()
