"""Grayscale texture features and conservative experimental decisions."""
import time

import cv2
import numpy as np

GROUPS = "ABCD"
KEYS = {
    "A": ("edge_density", "edge_density_half", "sobel_x", "sobel_y", "edge_tile_spread"),
    "B": ("lbp_nonuniform", "lbp_entropy", "lbp_flat", "lbp_histogram"),
    "C": ("fft_high", "fft_low", "fft_high_half", "fft_low_half"),
    "D": ("component_count", "small_large_ratio", "component_area_median",
          "component_tile_spread", "long_lines"),
}


def locate(gray):
    """Choose one compact feature envelope using only grayscale structure."""
    _, dark = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    edge = cv2.Canny(gray, 35, 100)
    candidates = []
    height, width = gray.shape
    for mask in (dark, edge):
        closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))
        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            area = w * h
            fill = cv2.contourArea(contour) / area
            if not (x > 2 and y > 2 and x+w < width-2 and y+h < height-2 and
                    .055 < area/gray.size < .62 and .65 < w/h < 1.65 and fill > .42):
                continue
            score = fill * np.sqrt(area) * min(w/h, h/w)
            candidates.append((score, (x, y, w, h)))
    return max(candidates, default=(0, None))[1]


def measure(gray, visuals=False):
    gray = cv2.resize(gray, (256, 256), interpolation=cv2.INTER_AREA)
    small = cv2.resize(gray, (128, 128), interpolation=cv2.INTER_AREA)
    data, times = {}, {}

    start = time.perf_counter()
    edge = cv2.Canny(gray, 35, 100)
    gx = np.abs(cv2.Sobel(gray, cv2.CV_32F, 1, 0))
    gy = np.abs(cv2.Sobel(gray, cv2.CV_32F, 0, 1))
    tiles = (edge > 0).reshape(4, 64, 4, 64).mean(axis=(1, 3))
    data.update(edge_density=float((edge > 0).mean()),
                edge_density_half=float((cv2.Canny(small, 35, 100) > 0).mean()),
                sobel_x=float(gx.mean()), sobel_y=float(gy.mean()),
                directional_edge_density=[float((gx > 40).mean()), float((gy > 40).mean())],
                edge_tile_spread=float(tiles.std()), edge_tile_density=tiles.tolist())
    times["A"] = time.perf_counter() - start

    start = time.perf_counter()
    center = gray[1:-1, 1:-1].astype(np.int16)
    offsets = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0)]
    bits = np.array([gray[y:y+254, x:x+254] >= center for y, x in offsets])
    transitions = (bits != np.roll(bits, 1, axis=0)).sum(axis=0)
    lbp = np.where(transitions <= 2, bits.sum(axis=0), 9)
    hist = np.bincount(lbp.ravel(), minlength=10).astype(float) / lbp.size
    nonzero = hist[hist > 0]
    data.update(lbp_nonuniform=float(hist[9]), lbp_entropy=float(-sum(nonzero*np.log2(nonzero))),
                lbp_flat=float(hist[0]+hist[8]), lbp_histogram=hist.tolist())
    times["B"] = time.perf_counter() - start

    start = time.perf_counter()

    def spectrum(image):
        n = len(image)
        window = np.outer(np.hanning(n), np.hanning(n))
        power = np.abs(np.fft.fftshift(np.fft.fft2((image-image.mean())*window)))**2
        axis = np.fft.fftshift(np.fft.fftfreq(n))
        r = np.hypot(axis[:, None], axis)
        total = max(float(power[r > 0].sum()), 1e-12)
        bands = [float(power[(r > lo) & (r <= hi)].sum()/total)
                 for lo, hi in zip((0, .06, .18), (.06, .18, .72))]
        return power, bands

    power, full_bands = spectrum(gray)
    _, half_bands = spectrum(small)
    data.update(fft_low=full_bands[0], fft_high=full_bands[2],
                fft_low_half=half_bands[0], fft_high_half=half_bands[2],
                fft_bands=full_bands, fft_bands_half=half_bands)
    times["C"] = time.perf_counter() - start

    start = time.perf_counter()
    binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)[1]
    _, components, stats, centers = cv2.connectedComponentsWithStats(binary)
    areas = stats[1:, cv2.CC_STAT_AREA]
    valid = (areas >= 4) & (areas <= gray.size*.65)
    filtered = areas[valid]
    counts = np.histogram(filtered, bins=[4, 32, 128, 512, gray.size+1])[0]
    spatial = np.histogram2d(*centers[1:][valid].T, bins=4, range=[[0,256],[0,256]])[0]
    lines = cv2.HoughLinesP(edge, 1, np.pi/180, 34, minLineLength=48, maxLineGap=6)
    data.update(component_count=int(valid.sum()), small_large_ratio=float(counts[:2].sum()/max(1, counts[2:].sum())),
                component_area_median=float(np.median(filtered)) if len(filtered) else 0.,
                component_size_bins=counts.tolist(), component_tile_spread=float(spatial.std()/max(1,valid.sum())),
                component_tiles=spatial.tolist(), long_lines=len(lines) if lines is not None else 0)
    times["D"] = time.perf_counter() - start
    images = {}
    if visuals:
        palette = np.random.default_rng(42).integers(50, 255, (len(stats), 3), dtype=np.uint8)
        palette[0] = 0
        images = {"gray": gray, "edge": edge, "lbp": np.uint8(lbp * 28),
                  "fft": cv2.normalize(np.log1p(power), None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8),
                  "components": palette[components]}
    data["contrast"] = float(np.percentile(gray,90)-np.percentile(gray,10))
    return {"features": data, "seconds": times}, images


def vector(group, features):
    return np.concatenate([np.atleast_1d(features[k]) for k in KEYS[group]]).astype(float)


def predict(target, training, groups):
    if target is None or target["contrast"] < 15:
        return {"decision": "Unknown", "reason": "No localized object or insufficient grayscale contrast"}
    if min(sum(label == f for label, _ in training) for f in ("wire", "qr")) < 2:
        return {"decision": "Unknown", "reason": "Insufficient matched training folds"}
    distances = {"wire": [], "qr": []}
    for group in groups:
        vectors = np.array([vector(group, item) for _, item in training])
        span = np.maximum(np.std(vectors, axis=0), 1e-5)
        point = vector(group, target)
        for family in distances:
            centroid = vectors[[label == family for label, _ in training]].mean(axis=0)
            delta = (point-centroid)/span
            distances[family].append(float(np.mean(np.minimum(abs(delta), 6)**2)))
    score = {f: float(np.sqrt(np.mean(v))) for f, v in distances.items()}
    best, other = sorted(score, key=score.get)
    if score[best] > 2.4:
        decision, reason = "Unknown", "Outside development texture distance bound"
    elif (score[other]-score[best])/max(score[other], 1e-9) < .15:
        decision, reason = "Ambiguous", "Insufficient separation between family centroids"
    else:
        decision, reason = best, "Nearest development family with distance and margin checks"
    return {"decision": decision, "reason": reason, "uncalibratedDistances": score}


def training_for(prototypes, target_hash):
    return [(label, features) for digest, label, features in prototypes if digest != target_hash]


def combine(texture, qr_finders, chip_geometry):
    family = texture["decision"]
    supports = {f for f, yes in (("qr", qr_finders), ("wire", chip_geometry)) if yes}
    if len(supports) > 1 or (supports and family in {"qr", "wire"} and family not in supports):
        return {"decision": "Ambiguous", "reason": "Texture or supporting detectors contradict"}
    if family in supports:
        return {**texture, "reason": "Texture agrees with stored finder or chip color-plus-geometry evidence"}
    return {"decision": "Unknown" if family in {"qr", "wire"} else family,
            "reason": "No mutually corroborating texture and supporting evidence"}
