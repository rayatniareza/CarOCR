"""Enrich interpretation without rerunning classification or changing results."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from review import render


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    root=args.output.resolve()
    report=json.loads((root/"classification-results.json").read_text(encoding="utf-8"))
    frozen=json.loads((root/"experiment-source-hashes.json").read_text())
    assert hashlib.sha256(Path(__file__).with_name("classifier.py").read_bytes()).hexdigest()==frozen["classifier.py"]
    # Preserve the initial generated page/data. Classifier results and all images
    # remain unchanged; add the actual measured limitations prominently.
    for name in ("index.html","review-data.js"):
        before=root/(Path(name).stem+"-initial"+Path(name).suffix)
        if before.exists():raise ValueError("Refusing to overwrite initial review")
        (root/name).rename(before)
    render(root,report)
    interpretation={
        "classifierDecisionsAndScoresModified":False,
        "classifierCodeMatchesAsExecutedHash":True,
        "referencePrototypeCaveat":"Exact annotated E-1 reference: QR geometry A/B unknown; C is a prototype self-match. Other normalized candidates from that source provide A/B QR clues.",
        "wirePrototypeCaveat":"Wire prototype C self-match is not independent wire validation. B finds positive contact motifs on another source but its evidence conflicts with A across candidates.",
        "methodRecommendation":"Retain independent A/B evidence and D abstention as review aids; C is not validated for cross-card layout selection. Do not select an operational winner.",
        "additionalVariant":"Colored/stamped header sample-009 remains ambiguous; cannot distinguish overlay from separate printed variant without owner confirmation.",
        "accuracyClaimed":False,
    }
    with (root/"interpretation.json").open("x",encoding="utf-8") as file:json.dump(interpretation,file,indent=2)
    print(json.dumps(interpretation))


if __name__=="__main__":main()
