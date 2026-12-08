"""Apply fixed-window refinement ablations to existing private candidates only."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("prior", "normalization", "input", "annotation", "deps", "output"):
        parser.add_argument("--" + opt, type=Path, required=True)
    args = parser.parse_args()
    sys.path[:0] = [str(args.deps), str(Path.cwd())]
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw
    from vehicle_ocr.windows import create_private_directory, check_private
    from detectors import crop_region, metallic_masks
    from refinement import CHIP, QR, evidence, probe, propose, reflection_mask, representations
    from refinement_review import render

    cv2.setNumThreads(1)
    previous = load(args.prior / "localized-results.json")
    normalization = load(args.normalization / "comparison.json")
    old_candidates = {r["folder"]: {c["id"]: c for c in r["candidates"]} for r in normalization["records"]}
    search = previous["searchRegion"]
    rectangle = search["normalizedXYWH"]
    assert search["canonicalDimensions"] == [1600, 1000]
    assert search["pixelXYWH"] == [90, 250, 410, 340]
    assert rectangle == [.05625, .25, .25625, .34]
    sources = previous["sources"]
    assert len(sources) == len({s["sourceSha256"] for s in sources}) == 15
    confirmed = {s["sourceSha256"]: s["combined"]["decision"] for s in sources
                 if s["combined"]["decision"] in ("QR-type", "Chip / wire-type")}
    assert Counter(confirmed.values()) == {"QR-type": 3, "Chip / wire-type": 4}
    fingerprints = {p: digest(p) for p in (args.annotation, args.prior / "localized-results.json",
                                            args.normalization / "comparison.json",
                                            Path(__file__).with_name("detectors.py"))}
    for manifest in ("recognition-v2-implementation-freeze.json", "recognition-v2-baseline-freeze.json"):
        for name, sha in load(Path("docs/quality") / manifest)["files"].items():
            path = Path(name)
            assert digest(path) == sha
            fingerprints[path] = sha
    for row in sources:
        path = args.input / row["sourceFilename"]
        assert digest(path) == row["sourceSha256"]
        fingerprints[path] = row["sourceSha256"]
        for candidate in row["candidates"]:
            path = args.normalization / row["sample"] / old_candidates[row["sample"]][candidate["id"]]["standardized"]["full"]
            assert digest(path) == candidate["normalizedSha256"]
            fingerprints[path] = candidate["normalizedSha256"]
    root = args.output.resolve()
    create_private_directory(root)
    check_private(root)
    protocol = Path(__file__).with_name("REFINEMENT.md")
    shutil.copyfile(protocol, root / "failure-analysis-and-protocol.md")
    failure_lines = [line.split("|")[1:3] for line in protocol.read_text(encoding="utf-8").splitlines()
                     if line.startswith("| 0")]
    failures = {"sample-" + sample.strip(): reason.strip() for sample, reason in failure_lines}
    assert set(failures) == {s["sample"] for s in sources if s["combined"]["decision"] in ("Unknown", "Ambiguous")}

    def visuals(folder, rgb, local, probes):
        folder.mkdir()
        Image.fromarray(rgb).save(folder / "normalized.png")
        Image.fromarray(local).save(folder / "original-crop.png")
        views = representations(local)
        for name, image in views.items():
            if name != "original":
                Image.fromarray(image).save(folder / f"{name}.png")
        for variant in ("original", "white_balance", "illumination", "local_contrast", "reflection_aware"):
            masks, _ = metallic_masks(views.get(variant, local))
            for name, mask in masks.items():
                if variant == "reflection_aware":
                    mask = np.where(reflection_mask(local), 0, mask).astype(np.uint8)
                Image.fromarray(mask).save(folder / f"mask-{variant}-{name}.png")
        for name, record in probes["qr"].items():
            overlay = Image.fromarray(local.copy())
            draw = ImageDraw.Draw(overlay)
            for q in record["geometry"]:
                pts = [tuple(p) for p in q]
                draw.line(pts + pts[:1], fill="#e20062", width=3)
            for triple in record["finders"]:
                for x, y, w, h in triple:
                    draw.rectangle((x, y, x + w - 1, y + h - 1), outline="#6830df", width=2)
            overlay.save(folder / f"qr-{name}.png")
        for name, record in probes["chip"].items():
            overlay = Image.fromarray(local.copy())
            draw = ImageDraw.Draw(overlay)
            for c in record["candidates"]:
                if c["positive"]:
                    points = [tuple(p) for p in c["contour"]]
                    draw.line(points + points[:1], fill="#008548", width=3)
                    x, y, _, _ = c["rectangle"]
                    for x0, y0, x1, y1, _ in c["contact"]["lines"]:
                        draw.line((x+x0, y+y0, x+x1, y+y1), fill="#008ed0", width=2)
            overlay.save(folder / f"chip-{name}.png")

    rows = []
    started = time.perf_counter()
    for source in sources:
        sample = source["sample"]
        rows_dir = root / sample
        rows_dir.mkdir()
        results, visual_ids = {}, []
        prior_decision = source["combined"]["decision"]
        primary_id = source["primaryCandidateId"]
        pinned = source["sourceSha256"] in confirmed
        inputs = {}
        for c in source["candidates"]:
            identifier = c["id"]
            geometry = old_candidates[sample][identifier]
            path = args.normalization / sample / geometry["standardized"]["full"]
            with Image.open(path) as image:
                rgb = np.array(image.convert("RGB"))
            local, edges = crop_region(rgb, rectangle)
            assert edges == [90, 250, 500, 590]
            methods = probe(local)
            gray = cv2.cvtColor(local, cv2.COLOR_RGB2GRAY)
            results[identifier] = {
                "probes": methods, "evidence": evidence(methods),
                "previous": c["localized"]["combined"]["decision"],
                "orientationVerified": c["orientationVerified"],
                "cardBox": geometry["geometry"]["cardBox"],
                "edgeSupport": geometry["edgeSupport"], "boundaryAreaFraction": geometry["areaFraction"],
                "flags": geometry["qualityFlags"],
                "cropDiagnostics": {"contrastP90P10": float(np.percentile(gray,90)-np.percentile(gray,10)),
                                    "laplacianVariance": float(cv2.Laplacian(gray, cv2.CV_32F).var()),
                                    "clippedNeutralHighlightFraction": float(reflection_mask(local).mean())},
            }
            inputs[identifier] = path
        eligible = source["sideEstablished"] and source["uprightOrientationEstablished"]
        primary = results.get(primary_id)
        decision = propose(prior_decision, pinned, primary["probes"] if primary else None,
                           [c["probes"] for c in results.values() if c["orientationVerified"]], eligible)
        if primary:
            visual_ids.append(primary_id)
            if sample in failures:
                primary_signature = {k for k, v in primary["evidence"].items() if v}
                alternate = next((name for name, c in results.items() if name.startswith("E-") and
                                  {k for k, v in c["evidence"].items() if v} - primary_signature), None)
                if alternate is None:
                    alternate = next((name for name, c in results.items()
                                      if {k for k, v in c["evidence"].items() if v} - primary_signature), None)
                if alternate:
                    visual_ids.append(alternate)
        for identifier in visual_ids:
            with Image.open(inputs[identifier]) as image:
                rgb = np.array(image.convert("RGB"))
            visuals(rows_dir / identifier, rgb, crop_region(rgb, rectangle)[0], results[identifier]["probes"])
        row = {"sample": sample, "sourceSha256": source["sourceSha256"], "previous": prior_decision,
               "proposal": decision, "sideEstablished": source["sideEstablished"],
               "orientationEstablished": source["uprightOrientationEstablished"],
               "failureAnalysis": failures.get(sample), "visualCandidates": visual_ids, "candidates": results}
        rows.append(row)
        save(rows_dir / "results.json", row)
        print(sample, decision["decision"], flush=True)

    def method_summary(family, name, positive, baseline):
        prior_positive = {r["sample"] for r in rows if any(baseline(c) for c in r["candidates"].values())}
        new_positive = {r["sample"] for r in rows if any(positive(c) for c in r["candidates"].values())}
        return {"familyEvidence": family, "method": name, "positiveSources": sorted(new_positive),
                "gainedVersusControl": sorted(new_positive - prior_positive),
                "lostVersusControl": sorted(prior_positive - new_positive)}

    summary = []
    for name in QR:
        for provider in ("geometry", "finders"):
            summary.append(method_summary("qr", name + "/" + provider,
                lambda c: bool(c["probes"]["qr"][name][provider]),
                lambda c: bool(c["probes"]["qr"]["gray"][provider])))
    for name in CHIP:
        summary.append(method_summary("wire", name,
            lambda c: c["probes"]["chip"][name]["positive"],
            lambda c: c["probes"]["chip"]["original"]["positive"]))
    for name in ("HSV", "LAB", "union", "connected_component", "contour", "without_pad_gate"):
        def passes(c):
            for item in c["probes"]["chip"]["original"]["candidates"]:
                if name in item["color"] and item["color"][name] >= .20 and item["contact"]["positive"]:
                    return True
                if name == "connected_component" and item["proposal"] != "dark_contour_with_color_support" and item["positive"]:
                    return True
                if name == "contour" and item["proposal"] == "dark_contour_with_color_support" and item["positive"]:
                    return True
                if name == "without_pad_gate" and item["color"]["union"] >= .20:
                    return True
            return False
        summary.append(method_summary("wire", name, passes, lambda c: c["probes"]["chip"]["original"]["positive"]))
    totals = {
        "decisions": dict(Counter(r["proposal"]["decision"] for r in rows)),
        "confirmedPreserved": sum(r["proposal"]["ownerRegressionPinned"] and r["proposal"]["decision"] == r["previous"] for r in rows),
        "incorrectAgainstConfirmed": sum(r["proposal"]["decision"] != r["previous"] for r in rows if r["proposal"]["ownerRegressionPinned"]),
        "experimentalWouldChange": [r["sample"] for r in rows if r["proposal"]["wouldChangeConfirmed"]],
        "newlyClassified": [r["sample"] for r in rows if r["failureAnalysis"] and r["proposal"]["decision"] in confirmed.values()],
        "qrSeconds": {m: sum(c["probes"]["qr"][m]["seconds"] for r in rows for c in r["candidates"].values()) for m in QR},
        "chipSeconds": {m: sum(c["probes"]["chip"][m]["seconds"] for r in rows for c in r["candidates"].values()) for m in CHIP},
        "wallSeconds": time.perf_counter() - started,
    }
    assert totals["confirmedPreserved"] == 7 and all(digest(path) == sha for path, sha in fingerprints.items())
    report = {"sources": rows, "search": rectangle, "summary": totals, "methodComparison": summary,
              "uniqueSources": len(rows), "candidateCount": sum(len(r["candidates"]) for r in rows),
              "confirmedLabelsBySourceSha256": confirmed, "inputFingerprintsVerified": len(fingerprints),
              "productionActivation": False, "independentAccuracy": None}
    save(root / "refinement-results.json", report)
    render(root, report)
    print(json.dumps(totals), flush=True)


if __name__ == "__main__":
    main()
