"""Verify exact search crops, masks, source identity and frozen baselines."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import unquote,urlsplit


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--annotation",required=True,type=Path)
    p.add_argument("--deps",required=True,type=Path)
    args=p.parse_args()
    sys.path.insert(0,str(args.deps))
    import numpy as np
    from PIL import Image
    import detectors as engine
    root=args.output.resolve()
    report=json.loads((root/"localized-results.json").read_text(encoding="utf-8"))
    prior=json.loads((root/"input-integrity-before.json").read_text(encoding="utf-8"))
    sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    assert len(report["sources"])==len({r["sourceSha256"] for r in report["sources"]})==15
    assert sum(r["candidateCount"] for r in report["sources"])==194
    assert sha(args.annotation)==prior["annotation"]
    assert all(sha(Path.cwd()/p)==h for p,h in prior["production"].items())
    assert all(sha(Path(p))==h for p,h in prior["candidates"].items())
    frozen=json.loads((root/"algorithm-and-search-freeze.json").read_text(encoding="utf-8"))
    assert frozen["detectorSha256"]==sha(Path(__file__).with_name("detectors.py"))
    assert frozen["configuration"]==engine.CONFIG
    assert report["summary"]["accuracy"] is None
    crops=0;masks=0
    for row in report["sources"]:
        assert sha(root/row["sample"]/"original.jpg")==row["sourceSha256"]
        for candidate in row["candidates"]:
            assert candidate["localized"]["searchPixelEdges"]==[90,250,500,590]
            assert candidate["localized"]["exactPrintedLayoutId"] is None
            assert not candidate["localized"]["qr"]["payloadDecoded"]
        for asset in row["visualAssets"]:
            folder=root/asset["folder"]
            assert sha(folder/"normalized.png")==asset["sourcePngSha256"]
            with Image.open(folder/"normalized.png") as original:
                local,edges=engine.crop_region(np.array(original.convert("RGB")),report["searchRegion"]["normalizedXYWH"])
            with Image.open(folder/"search-region.png") as crop:
                assert crop.size==(410,340) and np.array_equal(np.array(crop),local)
            computed,_=engine.metallic_masks(local)
            for name,expected in computed.items():
                with Image.open(folder/("mask-"+name.lower()+".png")) as actual:
                    assert np.array_equal(np.array(actual),expected)
                masks+=1
            crops+=1
    class Assets(HTMLParser):
        def __init__(self):super().__init__();self.assets=[];self.cards=0
        def handle_starttag(self,tag,attrs):
            values=dict(attrs)
            if tag=="article" and "data-source" in values:self.cards+=1
            key="src" if tag in ("img","script") else "href" if tag=="a" else None
            if key and key in values:self.assets.append(values[key])
    parsed=Assets();parsed.feed((root/"index.html").read_text(encoding="utf-8"))
    assert parsed.cards==15
    links=0
    for asset in parsed.assets:
        url=urlsplit(asset);assert not url.scheme and not url.netloc
        if not url.path:continue
        target=(root/unquote(url.path)).resolve()
        assert target.is_relative_to(root) and target.is_file(),asset
        links+=1
    baseline_counts=[]
    for name in ("recognition-v2-implementation-freeze.json","recognition-v2-baseline-freeze.json"):
        freeze=json.loads((Path.cwd()/"docs/quality"/name).read_text())
        assert all(sha(Path.cwd()/p)==h for p,h in freeze["files"].items())
        baseline_counts.append(len(freeze["files"]))
    result={"uniqueSources":15,"candidateEvaluationsVerified":194,"exactSearchCropsVerified":crops,
            "exactSegmentationMasksVerified":masks,"localLinksVerified":links,
            "unchangedOwnerFieldAnnotation":True,"normalizationAndOperationalSourcesUnchanged":True,
            "detectorsAndThresholdsUnchangedSinceEvaluation":True,"frozenHashCountsVerified":baseline_counts,
            "accuracyNotClaimed":True,"noPayloadDecode":True}
    with (root/"verification.json").open("x",encoding="utf-8") as file:json.dump(result,file,indent=2)
    print(json.dumps(result))


if __name__=="__main__":main()
