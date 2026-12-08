"""Non-generative, crop-only ablations for the frozen localized experiment."""
import time

import cv2
import numpy as np

from detectors import chip_detect, nested_finders, texture

CHIP = ("original", "white_balance", "illumination", "local_contrast", "reflection_aware")
QR = ("gray", "clahe", "adaptive", "otsu", "scaled", "sharpened")


def representations(rgb):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2., tileGridSize=(6, 6))
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    border = np.concatenate((rgb[:12].reshape(-1, 3), rgb[-12:].reshape(-1, 3),
                             rgb[:, :12].reshape(-1, 3), rgb[:, -12:].reshape(-1, 3)))
    median = np.maximum(1, np.median(border, axis=0))
    gains = np.clip(np.mean(median) / median, .88, 1.12)
    balanced = np.uint8(np.clip(rgb * gains, 0, 255))
    luminance = lab[:, :, 0]
    light = cv2.GaussianBlur(luminance.astype(np.float32), (0, 0), 24)
    flat = np.uint8(np.clip(luminance - light + np.median(light), 0, 255))

    def replace_luma(value):
        copy = lab.copy()
        copy[:, :, 0] = value
        return cv2.cvtColor(copy, cv2.COLOR_LAB2RGB)

    return {
        "original": rgb, "white_balance": balanced, "illumination": replace_luma(flat),
        "local_contrast": replace_luma(clahe.apply(luminance)),
        "gray": gray, "clahe": clahe.apply(gray),
        "adaptive": cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 5),
        "otsu": cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
        "scaled": cv2.resize(gray, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC),
        "sharpened": cv2.addWeighted(gray, 1.35, cv2.GaussianBlur(gray, (0, 0), .9), -.35, 0),
    }


def qr_probe(gray, original, scale):
    """Isolate one representation and both geometry providers; never decode."""
    start = time.perf_counter()
    _, triples = nested_finders(gray)
    pad = 16
    diagnostic = cv2.copyMakeBorder(gray, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=255)
    ok, points = cv2.QRCodeDetector().detect(diagnostic)
    geometry = []
    if ok and points is not None:
        q = (points.reshape(4, 2) - pad) / scale
        lengths = np.linalg.norm(np.roll(q, -1, axis=0) - q, axis=1)
        if (min(lengths) >= 12 and max(lengths) / min(lengths) <= 1.8
                and (q >= 0).all() and (q[:, 0] < original.shape[1]).all()
                and (q[:, 1] < original.shape[0]).all()):
            x, y, w, h = cv2.boundingRect(q)
            metrics = texture(original[y:y+h, x:x+w])
            if matrix_evidence(metrics):
                geometry.append(q.tolist())
    finders = []
    for triple in triples:
        x, y, w, h = (round(v / scale) for v in triple["boundingRectangle"])
        if matrix_evidence(texture(original[y:y+h, x:x+w])):
            finders.append([[round(v / scale) for v in rect] for rect in triple["finderRectangles"]])
    return {"geometry": geometry, "finders": finders, "seconds": time.perf_counter() - start}


def matrix_evidence(metrics):
    return (metrics["contrast"] >= 35 and min(metrics["twoAxisTransitions"]) >= 6
            and .12 < metrics["blackFraction"] < .88)


def reflection_mask(rgb):
    return (rgb.min(axis=2) >= 235) & (np.ptp(rgb, axis=2) <= 20)


def compact_chip(rgb, original, exclude_reflection=False):
    start = time.perf_counter()
    measured, masks = chip_detect(rgb)
    glare = reflection_mask(original)
    if exclude_reflection:
        # Mask highlights without inpainting or changing the contact edges.
        masks = {key: np.where(glare, 0, mask).astype(np.uint8) for key, mask in masks.items()}
    candidates = []
    for item in measured["candidates"]:
        x, y, w, h = item["rectangle"]
        usable = ~glare[y:y+h, x:x+w] if exclude_reflection else np.ones((h, w), bool)
        support = {k: float(np.mean((m[y:y+h, x:x+w] > 0) & usable)) for k, m in masks.items()}
        color = masks["union"][y:y+h, x:x+w]
        _, _, components, _ = cv2.connectedComponentsWithStats(color)
        connected_fraction = float(max(components[1:, cv2.CC_STAT_AREA], default=0) / color.size)
        geometry = item["contactGeometry"]
        candidates.append({"rectangle": item["rectangle"], "contour": item["contour"],
                           "proposal": item["proposalMethod"], "color": support,
                           "connectedColorFraction": connected_fraction,
                           "glareFraction": float(glare[y:y+h, x:x+w].mean()), "contact": geometry,
                           "positive": support["union"] >= .20 and geometry["positive"]
                           and (not exclude_reflection or connected_fraction >= .12)})
    return {"positive": any(c["positive"] for c in candidates), "candidates": candidates,
            "seconds": time.perf_counter() - start}


def probe(rgb):
    images = representations(rgb)
    qr = {name: qr_probe(images[name], images["gray"], 1.5 if name == "scaled" else 1)
          for name in QR}
    chip = {name: compact_chip(images[name] if name != "reflection_aware" else rgb, rgb,
                               name == "reflection_aware") for name in CHIP}
    return {"qr": qr, "chip": chip}


def evidence(probes):
    qr = [k for k, v in probes["qr"].items() if v["geometry"] or v["finders"]]
    chip = [k for k, v in probes["chip"].items() if v["positive"]]
    return {"qr": qr, "wire": chip}


def propose(previous, confirmed, primary, candidates, eligible):
    """Keep family evidence conservative; never count repeated candidates as votes."""
    if not candidates or not eligible or primary is None:
        raw = previous
        reason = "No existing normalized candidate" if primary is None else "Rear side or upright orientation remains unresolved"
    else:
        clues = evidence(primary)
        opposing = {f for candidate in candidates for f, hits in evidence(candidate).items() if hits}
        stable = [f for f, hits in clues.items() if len(hits) >= 2
                  and ("original" if f == "wire" else "gray") in hits]
        if len(opposing) > 1:
            raw = "Ambiguous"
            reason = "Opposing local evidence across upright candidates; repeated candidates cannot overrule it"
        elif len(stable) == 1:
            raw = {"wire": "Chip / wire-type", "qr": "QR-type"}[stable[0]]
            reason = "Leading upright candidate has original and enhanced positive evidence with no opposing local signal"
        else:
            raw = previous if previous in ("Ambiguous", "Unknown") else "Unknown"
            reason = "Leading candidate lacks corroborated local evidence"
    return {"experimentalUngatedByOwnerBaseline": raw,
            "decision": previous if confirmed else raw,
            "reason": reason,
            "ownerRegressionPinned": confirmed,
            "wouldChangeConfirmed": confirmed and raw != previous}
