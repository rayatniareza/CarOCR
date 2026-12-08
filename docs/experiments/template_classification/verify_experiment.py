"""Verify identities, registry gates and local visual assets without OCR."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import unquote,urlsplit


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--annotation",required=True,type=Path)
    p.add_argument("--experiment",required=True,type=Path)
    args=p.parse_args()
    root=args.output.resolve()
    report=json.loads((root/"classification-results.json").read_text(encoding="utf-8"))
    annotation=json.loads(args.annotation.read_text(encoding="utf-8"))
    old=json.loads((args.experiment/"comparison.json").read_text(encoding="utf-8"))
    assert len(report["sources"])==report["uniqueSourceImages"]==15
    assert len({r["sourceSha256"] for r in report["sources"]})==15
    count=sum(len(r["candidates"]) for r in report["sources"])
    assert count==sum(len(r["candidates"]) for r in old["records"])==194
    assert (root/"owner-annotation-unchanged.json").read_bytes()==args.annotation.read_bytes()
    association=report["roiAssociation"]
    assert association["sevenRectanglesAndFourAbsentFieldsPreserved"]==annotation["fields"]
    assert association["annotationSha256"]==hashlib.sha256(args.annotation.read_bytes()).hexdigest()
    assert association["originalTemplateId"]==annotation["templateId"]
    assert association["originalReferenceApproval"]==annotation["referenceApproval"]
    assert len([f for f in annotation["fields"].values() if f["status"]=="defined"])==7
    assert len([f for f in annotation["fields"].values() if f["status"]=="not_present"])==4
    from registry import DraftRegistry
    registry=DraftRegistry(report["registry"])
    try:registry.lookup("rear-qr-candidate-v1",operational=True)
    except PermissionError:pass
    else:raise AssertionError("Draft activation was allowed")
    assert registry.lookup("rear-wire-candidate-v1")["associatedFieldRoiConfiguration"] is None
    assert registry.lookup("rear-qr-candidate-v1")["associatedFieldRoiConfiguration"]["originalTemplateId"]==annotation["templateId"]
    for r in report["configuration"]["static_label_regions"]:
        a=[r[0]*1600,r[1]*1000,r[2]*1600,r[3]*1000]
        for field in annotation["fields"].values():
            if field["status"]!="defined":continue
            b=field["rectangle"]
            assert min(a[2],b["x"]+b["width"])<=max(a[0],b["x"]) or min(a[3],b["y"]+b["height"])<=max(a[1],b["y"])
    for row in report["sources"]:
        assert row["sourceSha256"]==hashlib.sha256((root/row["sample"]/"original.jpg").read_bytes()).hexdigest()
        if row["selectedCandidate"]:
            assert hashlib.sha256((root/row["sample"]/"normalized.png").read_bytes()).hexdigest()==row["selectedCandidate"]["normalizedSha256"]
        for candidate in row["candidates"]:
            for method,result in candidate["methods"].items():
                assert result["status"] in ("Identified","Ambiguous","Unknown","Unsupported","Normalization failed")
                if result["proposedLayoutId"]:
                    assert registry.lookup(result["proposedLayoutId"]) is not None
    class Assets(HTMLParser):
        def __init__(self):super().__init__();self.assets=[];self.sources=0
        def handle_starttag(self,tag,attrs):
            values=dict(attrs)
            if tag=="article" and "data-source" in values:self.sources+=1
            key="src" if tag in ("img","script") else "href" if tag=="a" else None
            if key and key in values:self.assets.append(values[key])
    parsed=Assets();parsed.feed((root/"index.html").read_text(encoding="utf-8"))
    assert parsed.sources==15
    checked=0
    for asset in parsed.assets:
        url=urlsplit(asset);assert not url.scheme and not url.netloc
        if not url.path:continue
        path=(root/unquote(url.path)).resolve()
        assert path.is_relative_to(root) and path.is_file(),asset
        checked+=1
    frozen=json.loads((Path.cwd()/"docs/quality/recognition-v2-implementation-freeze.json").read_text())
    assert all(hashlib.sha256((Path.cwd()/p).read_bytes()).hexdigest()==h for p,h in frozen["files"].items())
    baseline=json.loads((Path.cwd()/"docs/quality/recognition-v2-baseline-freeze.json").read_text())
    baseline_count=0
    for path,expected in baseline.get("files",{}).items():
        assert hashlib.sha256((Path.cwd()/path).read_bytes()).hexdigest()==expected
        baseline_count+=1
    result={"uniqueSourceImagesVerified":15,"normalizedCandidatesVerified":count,"localAssetLinksVerified":checked,
            "annotationBytesFieldsAnglesStatusAndOverlapPreserved":True,
            "classificationPatchesOutsideOwnerValueRectangles":True,"unverifiedActivationBlocked":True,
            "noRoisCopiedToWireLayout":True,"frozenSourceHashesVerified":len(frozen["files"]),
            "frozenBaselineHashesVerified":baseline_count}
    with (root/"verification.json").open("x",encoding="utf-8") as file:json.dump(result,file,indent=2)
    print(json.dumps(result))


if __name__=="__main__":main()
