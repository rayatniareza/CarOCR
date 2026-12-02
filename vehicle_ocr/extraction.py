"""Template-local ROI recognition and conservative machine acceptance policy."""
import io
import re
import time

from PIL import Image, ImageOps, ImageStat

from .errors import ServiceError
from .geometry import (color_landmarks, pixels, project, rectification, region_tokens,
                       validate_quad)
from .normalization import normalize
from .templates import label_key
from .validation import compatibility, validate
from .components import recognize_components
from .roi import prepare, profiles

VERSION = "roi-extraction/2"
POLICY_VERSION = "conservative-review/2"
SYNTHETIC_AUTO_ACCEPT = {"color", "fuel_type", "usage"}


def png_bytes(image):
    output = io.BytesIO()
    image.save(output, "PNG")
    return output.getvalue()


def _recognize(recognizer, image, profile, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ServiceError("extraction_budget_exhausted", 504)
    if not callable(getattr(recognizer, "recognize_region", None)):
        raise ServiceError("region_recognition_unavailable", 503)
    return recognizer.recognize_region(png_bytes(image), profile, timeout=min(15, remaining))


def _anchor_match(recognition, anchor, size):
    tokens = region_tokens(recognition, anchor["region"], size)
    return label_key(" ".join(t["text"] for t in tokens)) == label_key(anchor["text"])


def _text_alignment(image, template, recognizer, diagnostic, deadline):
    # Text landmarks allow approved real templates to be registered without
    # pretending that official cards contain synthetic colored fiducials.
    landmarks = template["alignment"]["landmarks"]
    for angle in (0, 90, 180, 270):
        rotated = image.rotate(angle, expand=True)
        recognition = diagnostic if angle == 0 else _recognize(
            recognizer, rotated, {"languages": ["fas", "eng"], "psm": 11}, deadline)
        points = []
        for landmark in landmarks:
            matches = [t for t in recognition.get("tokens", [])
                       if label_key(t["text"]) == label_key(landmark["text"])]
            if len(matches) != 1:
                break
            x, y, w, h = matches[0]["box"]
            points.append([x + w / 2, y + h / 2])
        if len(points) == 4:
            validate_quad(points, rotated.size)
            aligned, transform = rectification(rotated, landmarks, points, template["size"])
            transform["preRotationDegreesCCW"] = angle
            transform["preRotationInputSize"] = list(image.size)
            transform["inputFrame"] = "rotated_canonical_image_pixels"
            return aligned, transform
    raise ValueError("Text landmark alignment unavailable")


def detect_template(image, diagnostic, recognizer, registry, deadline):
    candidates, cache = [], {}
    for template in registry.templates:
        try:
            alignment = template["alignment"]
            if alignment["kind"] == "color_fiducials":
                points = color_landmarks(image, alignment["landmarks"])
                aligned, transform = rectification(image, alignment["landmarks"], points, template["size"])
            else:
                aligned, transform = _text_alignment(image, template, recognizer, diagnostic, deadline)
            cache_key = (tuple(template["size"]), tuple(round(v, 3) for v in transform["inverse"]),
                         transform.get("preRotationDegreesCCW", 0))
            if cache_key not in cache:
                cache[cache_key] = _recognize(
                    recognizer, ImageOps.autocontrast(aligned.convert("L")),
                    {"languages": ["fas", "eng"], "psm": 11,
                     "preprocessing": "alignment-gray-autocontrast/1"}, deadline)
            recognition = cache[cache_key]
            anchor_evidence = []
            identified = True
            for anchor in template["anchors"]:
                if _anchor_match(recognition, anchor, aligned.size):
                    continue
                anchor_crop = aligned.crop(pixels(anchor["region"], aligned.size))
                prepared_anchor, anchor_transform = prepare(anchor_crop, 3)
                observed = _recognize(recognizer, prepared_anchor, {"languages": ["eng"], "psm": 7,
                                        "preprocessing": "dedicated-identification-anchor/1"}, deadline)
                anchor_evidence.append({"region": anchor["region"], "transform": anchor_transform,
                                        "recognition": observed})
                if label_key(observed["rawText"]) != label_key(anchor["text"]):
                    identified = False
                    break
            if identified:
                recognition = {**recognition, "identificationAnchors": anchor_evidence}
                candidates.append((template, aligned, transform, recognition))
        except ValueError:
            continue
        # OCR/budget failures are intentionally not treated as "unsupported".
    if len(candidates) != 1:
        return None, {"status": "ambiguous" if candidates else "unsupported",
                      "reason": "multiple_template_matches" if candidates else "no_supported_template",
                      "candidateIds": [candidate[0]["id"] for candidate in candidates],
                      "registryDigest": registry.digest}
    template, aligned, transform, recognition = candidates[0]
    return candidates[0], {"status": "matched", "id": template["id"], "version": template["version"],
                          "kind": template["kind"], "detectedSide": template["side"],
                          "registryDigest": registry.digest, "transform": transform,
                          "alignmentRecognition": recognition, "calibratedConfidence": None}


def _profiles(kind):
    first = {"languages": ["fas", "eng"], "psm": 7, "preprocessing": "original_border/1"}
    second = {"languages": ["fas", "eng"], "psm": 13, "preprocessing": "gray_resize_autocontrast/1"}
    if kind == "latin":
        first.update(languages=["eng"], identifier=True)
        second.update(languages=["eng"], identifier=True,
                      whitelist="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-./")
    elif kind == "digits":
        # The unrestricted candidate remains primary. A whitelist must never
        # silently erase an erroneous O/I and thereby manufacture a valid ID.
        second["whitelist"] = "0123456789۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩"
    return first, second


def _source_polygon(box, transform):
    x0, y0, x1, y1 = box
    points = [project(transform["inverse"], point) for point in
              ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    angle = transform.get("preRotationDegreesCCW", 0)
    if angle:
        width, height = transform["preRotationInputSize"]
        if angle == 90:
            points = [[width - y, x] for x, y in points]
        elif angle == 180:
            points = [[width - x, height - y] for x, y in points]
        elif angle == 270:
            points = [[y, height - x] for x, y in points]
    return points


def accept_field(field, candidates, assigned, template_kind, quality_reasons=None):
    """Decision is independent of OCR score; structural validity is not truth."""
    reasons = list(quality_reasons or [])
    primary = candidates[0] if candidates else None
    value = primary["normalizedCandidate"] if primary else None
    if not assigned:
        reasons.append("label_assignment_unconfirmed")
    if not value:
        reasons.append("no_text_observed_not_proof_of_absence")
        status = "missing"
    elif primary["validation"]["status"] == "fail":
        status = "invalid"
        reasons.append("validation_failed")
    else:
        status = "uncertain"
        if primary["validation"]["status"] != "pass":
            reasons.append("domain_rules_incomplete")
    if candidates:
        reasons.extend(primary["normalization"]["warnings"])
    agreement = (len(candidates) >= 2 and value is not None and
                 all(c["normalizedCandidate"] == value for c in candidates))
    if not agreement:
        reasons.append("recognition_candidates_disagree" if len(candidates) > 1 else "second_recognition_strategy_unavailable")
    eligible = template_kind == "synthetic" and field in SYNTHETIC_AUTO_ACCEPT
    if not eligible:
        reasons.append("uncalibrated_field_requires_review")
    accepted = bool(eligible and agreement and assigned and status != "invalid" and not reasons)
    return {"policyVersion": POLICY_VERSION, "status": "accepted" if accepted else status,
            "acceptedValue": value if accepted else None,
            "acceptanceScope": "synthetic_transcription_only" if accepted else None,
            "valueState": "accepted" if accepted else ("invalid" if status == "invalid" else
                          "unverified_candidate" if value else "unavailable"),
            "reviewStatus": "not_required_synthetic" if accepted else "needs_review",
            "reviewReasons": sorted(set(reasons))}


def select_candidate(candidates, field):
    """Keep provenance/order immutable; selection never grants acceptance."""
    if not candidates:
        return None, "no_recognition"
    primary = candidates[0]
    segmented = next((c for c in candidates if c["profile"].get("segmented")
                      and c["normalizedCandidate"] is not None and c["validation"]["status"] != "fail"), None)
    if segmented and field in {"model_year", "capacity"} and (
            not re.fullmatch(r"[0-9]+", primary["rawText"].strip())
            or primary["normalizedCandidate"] == segmented["normalizedCandidate"]
            or primary["validation"]["status"] == "fail"):
        return segmented, "observed_component_recognition"
    if field == "national_id" and primary["validation"]["status"] == "fail":
        complete = next((c for c in candidates if c["profile"].get("segmented") and c["normalizedCandidate"]), None)
        if complete:
            return complete, "observed_component_recognition_requires_review"
    if not primary["normalizedCandidate"] or primary["validation"]["status"] == "fail":
        valid = [c for c in candidates if c["normalizedCandidate"] is not None
                 and c["validation"]["status"] != "fail" and not c["profile"].get("whitelist")
                 and not c["profile"].get("segmented")]
        if valid and len({c["normalizedCandidate"] for c in valid}) == 1:
            return valid[0], "unique_nonempty_supported_alternative"
        if field == "plate" and segmented:
            return segmented, "observed_component_recognition"
        if not primary["normalizedCandidate"]:
            nonempty = [c for c in candidates if c["normalizedCandidate"] is not None]
            if nonempty:
                return nonempty[0], "nonempty_unverified_alternative"
    return primary, "primary_preserved"


def extract_field(key, spec, image, transform, template, full_recognition, recognizer, submitted_side, deadline):
    box = pixels(spec["region"], image.size)
    crop = image.crop(box)
    label_tokens = region_tokens(full_recognition, spec["labelRegion"], image.size)
    label_text = " ".join(token["text"] for token in label_tokens)
    assigned = label_key(label_text) == label_key(spec["label"])
    source = {"submittedSide": submitted_side, "sourceSide": template["side"],
              "templateId": template["id"], "templateVersion": template["version"],
              "normalizedBox": spec["region"], "box": box, "coordinateFrame": "template_pixels",
              "sourcePolygon": _source_polygon(box, transform), "sourceCoordinateFrame": "canonical_image_pixels"}
    candidates, errors = [], []
    contrast = ImageStat.Stat(crop.convert("L")).stddev[0]
    strategies = list(_profiles(spec["profile"]))
    strategies += profiles(spec["profile"])[:1]
    for index, profile in enumerate(strategies):
        profile = {**profile, "fieldKey": key}
        scale = 1 if index == 0 else 2
        if index >= 2:
            scale = profile["scale"]
            processed, tight_transform = prepare(crop, scale)
            profile["preprocessing"] = tight_transform["version"]
        else:
            processed = crop if index == 0 else ImageOps.autocontrast(crop.convert("L").resize(
                (crop.width * scale, crop.height * scale), Image.Resampling.BICUBIC))
            processed = ImageOps.expand(processed, border=10, fill="white")
        try:
            recognition = _recognize(recognizer, processed, profile, deadline)
        except ServiceError as exc:
            errors.append(exc.code)
            # Never promote a fallback as an accepted primary transcription.
            if not candidates:
                break
            continue
        raw = recognition["rawText"]
        if len(raw) > 256:
            errors.append("field_text_exceeds_limit")
            break
        normalized = normalize(key, raw, template.get("validation", {}).get("vocabularyMappings", {}).get(key),
                               spec.get("bidiPolicy"))
        candidates.append({"id": f"{key}/strategy-{index + 1}", "rawText": raw,
                           "normalizedCandidate": normalized["value"], "normalization": normalized,
                           "validation": validate(key, normalized["value"], template.get("validation")),
                           "recognition": recognition, "source": source, "profile": profile,
                           "cropTransform": ({"scale": scale, "border": 10,
                                             "roiToTemplate": [1 / scale, 0, box[0] - 10 / scale,
                                                               0, 1 / scale, box[1] - 10 / scale]}
                                             if index < 2 else {**tight_transform,
                                                 "roiToTemplate": [1 / scale, 0, box[0] + tight_transform["innerBox"][0] - 16 / scale,
                                                                   0, 1 / scale, box[1] + tight_transform["innerBox"][1] - 16 / scale]})})
    if candidates and (spec["profile"] == "digits" or key == "plate"):
        try:
            recognition = recognize_components(key, crop, lambda img, profile: _recognize(
                recognizer, img, {**profile, "fieldKey": key}, deadline))
            normalized = normalize(key, recognition["rawText"])
            candidates.append({"id": key + "/components", "rawText": recognition["rawText"],
                               "normalizedCandidate": normalized["value"], "normalization": normalized,
                               "validation": validate(key, normalized["value"], template.get("validation")),
                               "recognition": recognition, "source": source, "profile": {"segmented": True},
                               "cropTransform": {"coordinateFrame": "field_crop_pixels", "templateOffset": box[:2]}})
        except ServiceError as exc:
            errors.append(exc.code)
    primary, selection_reason = select_candidate(candidates, key)
    # Thresholds here are synthetic test gates, not real-image quality claims.
    quality_reasons = errors + (["low_contrast_synthetic_roi"] if template["kind"] == "synthetic" and 0 < contrast < 15 else [])
    selected_first = ([primary] + [c for c in candidates if c is not primary]) if primary else []
    if primary is not None and primary is not candidates[0]:
        quality_reasons.append("alternative_selected_requires_review")
    decision = accept_field(key, selected_first, assigned, template["kind"], quality_reasons)
    if primary is None and errors:
        decision["status"] = "uncertain"
        decision["valueState"] = "unavailable"
    return {
        "status": decision.pop("status"), **decision, "rawText": primary["rawText"] if primary else None,
        "primaryRawText": candidates[0]["rawText"] if candidates else None,
        "selection": {"version": "evidence-selection/2", "candidateId": primary["id"] if primary else None,
                      "reason": selection_reason},
        "availability": "unreadable" if primary is None and errors else
                        "no_text_observed" if not primary or not primary["normalizedCandidate"] else "observed",
        "normalizedCandidate": primary["normalizedCandidate"] if primary else None,
        "normalization": primary["normalization"] if primary else None,
        "sourceSide": template["side"], "source": source, "candidates": candidates,
        "assignment": {"status": "assigned" if assigned else "uncertain",
                       "labelText": label_text, "expectedLabel": spec["label"],
                       "labelTokens": label_tokens, "labelRegion": spec["labelRegion"],
                       "templateId": template["id"], "calibratedConfidence": None},
        "validation": primary["validation"] if primary else {"status": "not_run"},
        "structuredCandidate": (
            {"displayedText": primary["rawText"], "components": primary["validation"]["components"],
             "sourceCandidateId": primary["id"], "componentLocations": (
                 "field_crop_pixels" if primary["profile"].get("segmented") else "not_individually_localized"),
             "observations": primary["recognition"].get("components", [])}
            if key == "plate" and primary and primary["validation"].get("components") else None),
        "quality": {"method": "roi-contrast/1", "contrastStdDev": contrast,
                    "calibratedQuality": None, "scope": "field_region"},
    }


def extract_side(image_data, diagnostic, recognizer, registry, submitted_side, deadline):
    with Image.open(io.BytesIO(image_data)) as image:
        matched, detection = detect_template(image, diagnostic, recognizer, registry, deadline)
        if matched is None:
            return detection, {}, []
        template, aligned, transform, full_recognition = matched
        fields = {}
        for key, spec in template["fields"].items():
            fields[key] = extract_field(key, spec, aligned, transform, template, full_recognition,
                                        recognizer, submitted_side, deadline)
        finding = compatibility(fields, template.get("validation", {}))
        if finding["outcome"] == "fail":
            for key in ("system", "type"):
                if key in fields:
                    # Preserve independent field validation; the relationship
                    # finding cannot prove which transcription is incorrect.
                    fields[key].update(acceptedValue=None, reviewStatus="needs_review", acceptanceScope=None)
                    if fields[key]["status"] == "accepted":
                        fields[key].update(status="uncertain", valueState="unverified_candidate")
                    fields[key]["crossFieldConflicts"] = [finding]
                    fields[key]["reviewReasons"].append("system_type_mismatch")
        return detection, fields, [finding]
