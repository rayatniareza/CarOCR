"""Actual OCR benchmark against a pinned Git implementation, without checkout/reset."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

from vehicle_ocr.evaluation import rate, score_pairs

RUNNER = r'''
import json,sys,time
from pathlib import Path
from vehicle_ocr.ocr import Tesseract
from vehicle_ocr.pipeline import process
from vehicle_ocr.templates import TemplateRegistry
manifest=Path(sys.argv[1]); dataset=json.loads(manifest.read_text(encoding="utf-8"))
registry=TemplateRegistry(sys.argv[2]); engine=Tesseract(); records=[]
for case in dataset["cases"]:
    data=(manifest.parent/case["image"]).read_bytes()
    media="image/png" if data.startswith(b"\x89PNG") else "image/jpeg"
    started=time.perf_counter()
    snapshot=process({case["side"]:(data,media)},engine,registry)
    assert not (set(snapshot["acceptedFields"]) - {"usage","fuel_type","color"}), "Critical acceptance policy regression"
    elapsed=time.perf_counter()-started
    records.append({"caseId":case["id"],"seconds":elapsed,"snapshot":snapshot})
with Path(sys.argv[3]).open("x",encoding="utf-8") as handle:
    json.dump({"engineVersion":engine.version,"models":engine.model_versions,
               "registryDigest":registry.digest,"records":records},handle,ensure_ascii=False)
'''


def summarize(dataset, execution):
    pairs = [(case, next(r["snapshot"] for r in execution["records"] if r["caseId"] == case["id"]))
             for case in dataset["cases"]]
    matched, rejected, negatives, positives = [], 0, 0, 0
    matched_positive = 0
    for case, snapshot in pairs:
        found = any(s.get("template", {}).get("status") == "matched" for s in snapshot["sides"].values())
        if found:
            matched.append((case, snapshot))
        if case.get("expectedTemplateOutcome", "reject" if case["capture"] == "unsupported" else "match") == "reject":
            negatives += 1
            rejected += not found
        else:
            positives += 1
            matched_positive += found
    times = sorted(r["seconds"] for r in execution["records"])
    return {
        "all": score_pairs(pairs, dataset["scope"]),
        "templateMatched": score_pairs(matched, dataset["scope"]),
        "templateRejectionAccuracy": rate(rejected, negatives),
        "supportedTemplateMatchRate": rate(matched_positive, positives),
        "runtimeSeconds": {"mean": statistics.mean(times), "median": statistics.median(times),
                           "p95NearestRank": times[max(0, (95 * len(times) + 99) // 100 - 1)],
                           "maximum": max(times), "documents": len(times)},
    }


def run(args):
    root = Path.cwd()
    manifest = Path(args.dataset).resolve()
    output = Path(args.output).resolve()
    if output.exists():
        raise ValueError("Never overwrite measured results")
    dataset = json.loads(manifest.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix=".ocr-benchmark-", dir=root) as directory:
        directory = Path(directory)
        if args.baseline_commit:
            paths = subprocess.check_output(
                ["git", "ls-tree", "-r", "--name-only", args.baseline_commit, "vehicle_ocr"], text=True).splitlines()
            for name in paths:
                if Path(name).suffix not in {".py", ".json"}:
                    continue
                target = directory / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(subprocess.check_output(["git", "show", f"{args.baseline_commit}:{name}"]))
            cwd = directory
            registry = directory / "vehicle_ocr/templates/synthetic-v1.json"
        else:
            cwd = root
            registry = (root / args.templates).resolve()
        execution_path = directory / "execution.json"
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        subprocess.run([sys.executable, "-B", "-c", RUNNER, str(manifest), str(registry), str(execution_path)],
                       cwd=cwd, env=env, check=True)
        execution = json.loads(execution_path.read_text(encoding="utf-8"))
    result = {"scope": dataset["scope"], "split": dataset["split"], "datasetVersion": dataset["datasetVersion"],
              "implementation": args.baseline_commit or "working-tree-frozen-v2",
              "actualTesseract": True, "datasetSha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
              **summarize(dataset, execution), **execution}
    with output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"split": result["split"], "metrics": result["all"]["metrics"],
                      "templateMatched": result["templateMatched"]["metrics"]["exactMatch"],
                      "rejection": result["templateRejectionAccuracy"], "runtime": result["runtimeSeconds"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--templates", default="vehicle_ocr/templates/synthetic-v2.json")
    parser.add_argument("--baseline-commit")
    parser.add_argument("--output", required=True)
    run(parser.parse_args())
