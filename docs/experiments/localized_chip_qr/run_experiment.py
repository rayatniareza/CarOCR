"""Reproduce the isolated common-region chip/QR evaluation. No OCR."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path,value):
    with path.open("x",encoding="utf-8") as file:json.dump(value,file,ensure_ascii=False,indent=2,allow_nan=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--experiment",required=True,type=Path)
    p.add_argument("--previous",required=True,type=Path)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--annotation",required=True,type=Path)
    p.add_argument("--search-config",required=True,type=Path)
    p.add_argument("--deps",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    sys.path.insert(0,str(args.deps));sys.path.insert(0,str(Path.cwd()))
    import cv2
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont
    from vehicle_ocr.windows import create_private_directory,check_private
    import detectors as engine
    from review import render
    cv2.setNumThreads(1)
    cv2.setRNGSeed(20261207)

    def private(path):
        if path.exists():raise ValueError("Refusing to overwrite experiment artifacts")
        create_private_directory(path);check_private(path);return path

    root=private(args.output.resolve())
    old=json.loads((args.experiment/"comparison.json").read_text(encoding="utf-8"))
    previous=json.loads(args.previous.read_text(encoding="utf-8"))
    search=json.loads(args.search_config.read_text(encoding="utf-8"))
    assert search["purpose"]=="classification_only_not_field_roi"
    rectangle=search["normalizedXYWH"]
    annotation_bytes=args.annotation.read_bytes()
    before={str(p.relative_to(Path.cwd())):sha(p) for p in (Path.cwd()/"vehicle_ocr").rglob("*") if p.is_file() and p.suffix in (".py",".json")}
    source_hashes={r["filename"]:sha(args.input/r["filename"]) for r in old["records"]}
    candidate_hashes={str(args.experiment/r["folder"]/c["standardized"]["full"]):sha(args.experiment/r["folder"]/c["standardized"]["full"]) for r in old["records"] for c in r["candidates"]}
    assert all(r["sourceSha256"]==source_hashes[r["filename"]] for r in old["records"])
    dump(root/"input-integrity-before.json",{"production":before,"sources":source_hashes,"candidates":candidate_hashes,"annotation":sha(args.annotation),"previousClassification":sha(args.previous)})
    dump(root/"algorithm-and-search-freeze.json",{"detectorSha256":sha(Path(__file__).with_name("detectors.py")),
                                               "configuration":engine.CONFIG,"search":search})
    shutil.copyfile(args.search_config,root/"classification-search-region.json")
    previous_by_sha={r["sourceSha256"]:r for r in previous["sources"]}

    def diagnostic_overlay(local,result):
        image=Image.fromarray(local);draw=ImageDraw.Draw(image)
        for finding in result["qr"]["geometry"]:
            points=[tuple(p) for p in finding["polygon"]];draw.line(points+points[:1],fill="#e30055",width=3)
        for triple in result["qr"]["finderTriples"]:
            for x,y,w,h in triple["finderRectangles"]:draw.rectangle((x,y,x+w,y+h),outline="#d50080",width=3)
        for candidate in result["chip"]["candidates"]:
            if not candidate["positive"]:continue
            draw.line([tuple(p) for p in candidate["contour"]+candidate["contour"][:1]],fill="#008934",width=3)
            x,y,_,_=candidate["rectangle"]
            for x0,y0,x1,y1,_ in candidate["contactGeometry"]["lines"]:
                draw.line((x+x0,y+y0,x+x1,y+y1),fill="#00a0d0",width=2)
        return image

    def artifacts(folder,record):
        private(folder)
        path=Path(record["sourceCandidatePath"])
        shutil.copyfile(path,folder/"normalized.png")
        image=Image.open(path).convert("RGB")
        local,edges=engine.crop_region(np.array(image),rectangle)
        assert edges==record["localized"]["searchPixelEdges"]
        Image.fromarray(local).save(folder/"search-region.png")
        diagnostic_overlay(local,record["localized"]).save(folder/"detected-evidence.png")
        masks,_=engine.metallic_masks(local)
        for name,mask in masks.items():Image.fromarray(mask).save(folder/("mask-"+name.lower()+".png"))
        outline=image.copy();d=ImageDraw.Draw(outline)
        d.rectangle((edges[0],edges[1],edges[2]-1,edges[3]-1),outline="#0072db",width=5)
        outline.save(folder/"common-search-overlay.png")
        outline.thumbnail((520,325));outline.save(folder/"common-search-thumb.jpg",quality=88)
        image.thumbnail((520,325));image.save(folder/"normalized-thumb.jpg",quality=88)
        return {"folder":str(folder.relative_to(root)),"candidateId":record["id"],
                "candidateFamilyDecision":record["localized"]["combined"],"sourcePngSha256":sha(path)}

    rows=[];began=time.perf_counter()
    for number,source in enumerate(old["records"],1):
        folder=private(root/source["folder"])
        shutil.copyfile(args.input/source["filename"],folder/"original.jpg")
        with Image.open(args.experiment/source["folder"]/"original-display.png") as original:
            original.thumbnail((520,325));original.convert("RGB").save(folder/"original-thumb.jpg",quality=88)
        candidates=[]
        for c in source["candidates"]:
            path=args.experiment/source["folder"]/c["standardized"]["full"]
            with Image.open(path) as image:
                localized,_,_=engine.evaluate(np.array(image.convert("RGB")),rectangle)
            candidates.append({"id":c["id"],"normalizationMethod":c["provenance"],
                               "orientationVerified":c["orientationVerified"],"normalizedSha256":sha(path),
                               "sourceCandidatePath":str(path),"localized":localized})
        side_ok=source["side"]=="rear_evidence"
        orientation_ok=any(c["orientationVerified"] for c in candidates)
        combined=engine.aggregate(candidates,side_ok,orientation_ok)
        applicable=[c for c in candidates if c["orientationVerified"]] or candidates
        method_results={}
        for method,key,family in (("localizedQR","qr","qr"),("localizedChip","chip","wire")):
            positive=any(c["localized"][key]["positive"] for c in applicable)
            method_results[method]={"family":family if positive and side_ok and orientation_ok else "unknown",
                                    "positiveEvidence":positive,"sideOrientationEstablished":side_ok and orientation_ok,
                                    "positiveCandidates":sum(c["localized"][key]["positive"] for c in applicable),
                                    "seconds":sum(c["localized"][key]["seconds"] for c in candidates)}
        primary=next((c for c in candidates if c["id"].startswith("E-")),candidates[0] if candidates else None)
        chosen=[primary] if primary else []
        # If source-level evidence comes from another candidate, show that crop
        # explicitly rather than pretending the primary image supplied it.
        for key in ("qr","chip"):
            if primary and not primary["localized"][key]["positive"]:
                other=next((c for c in applicable if c["localized"][key]["positive"]),None)
                if other and all(other["id"]!=c["id"] for c in chosen):chosen.append(other)
        assets=[artifacts(folder/c["id"],c) for c in chosen]
        previous_row=previous_by_sha[source["sourceSha256"]]
        signature_counts=Counter(c["localized"]["combined"]["decision"] for c in candidates)
        rows.append({"sample":source["folder"],"sourceFilename":source["filename"],"sourceSha256":source["sourceSha256"],
                     "detectedSideEvidence":source["side"],"sideEstablished":side_ok,
                     "uprightOrientationEstablished":orientation_ok,"candidateCount":len(candidates),
                     "normalizationStatus":"experimental_candidates" if candidates else "Normalization failed",
                     "operationalBaselineStatus":source["baseline"]["status"],"operationalBaselineReason":source["baseline"].get("reason"),
                     "previousCombined":previous_row["methods"]["D"],"previousMethods":previous_row["methods"],
                     "localizedMethods":method_results,"combined":combined,"exactPrintedLayoutId":None,
                     "candidateConsistency":{"decisionCounts":dict(signature_counts),"allCandidatesSameDecision":len(signature_counts)<=1,
                                             "positiveFamilyConflict":len({c["localized"]["combined"]["family"] for c in applicable if c["localized"]["combined"]["family"]!="unknown"})>1},
                     "colorSpaceEvidence":{"HSVPositiveCandidates":sum(any(v["positive"] and v["colorFractions"]["HSV"]>=.2 for v in c["localized"]["chip"]["candidates"]) for c in candidates),
                                           "LABPositiveCandidates":sum(any(v["positive"] and v["colorFractions"]["LAB"]>=.2 for v in c["localized"]["chip"]["candidates"]) for c in candidates)},
                     "primaryCandidateId":primary["id"] if primary else None,"visualAssets":assets,"candidates":candidates})
        dump(folder/"result.json",rows[-1])
        print(json.dumps({"completedSources":number,"totalSources":15,"candidateCount":len(candidates),"decision":combined["decision"]}),flush=True)

    # Reference perturbations are consistency probes, never independent samples.
    sensitivity=[]
    calibration=search["derivation"]["observations"]
    for observation in calibration:
        row=next(r for r in old["records"] if r["folder"]==observation["sample"])
        c=next(c for c in row["candidates"] if c["id"]==observation["candidateId"])
        image=np.array(Image.open(args.experiment/row["folder"]/c["standardized"]["full"]).convert("RGB"))
        local,_=engine.crop_region(image,rectangle)
        reflection=local.copy();reflection[:,int(local.shape[1]*.45):int(local.shape[1]*.53)]=245
        variants={"base":local,"dark":np.uint8(local.astype(float)*.65),
                  "warm_white_balance":np.uint8(np.clip(local.astype(float)*np.array([1.10,1.0,.90]),0,255)),
                  "cool_white_balance":np.uint8(np.clip(local.astype(float)*np.array([.90,1.,1.10]),0,255)),
                  "blur9":cv2.GaussianBlur(local,(9,9),0),"reflection_stripe":reflection,
                  "half_resolution":cv2.resize(local,(local.shape[1]//2,local.shape[0]//2))}
        for name,probe in variants.items():
            qr=engine.qr_detect(probe);chip,_=engine.chip_detect(probe)
            sensitivity.append({"sample":row["folder"],"candidateId":c["id"],"variation":name,
                                "decision":engine.decision(qr["positive"],chip["positive"]),
                                "qrPositive":qr["positive"],"chipPositive":chip["positive"]})
    dump(root/"reference-sensitivity.json",sensitivity)
    summary={
        "uniqueSources":len(rows),"candidateEvaluations":sum(r["candidateCount"] for r in rows),
        "suitableRearSources":sum(r["sideEstablished"] and r["uprightOrientationEstablished"] for r in rows),
        "combinedDecisionCounts":dict(Counter(r["combined"]["decision"] for r in rows)),
        "localizedQRSourceCounts":dict(Counter(r["localizedMethods"]["localizedQR"]["family"] for r in rows)),
        "localizedChipSourceCounts":dict(Counter(r["localizedMethods"]["localizedChip"]["family"] for r in rows)),
        "previousCombinedFamilyCounts":dict(Counter(r["previousCombined"]["proposedFamily"] for r in rows)),
        "previousCombinedStatusCounts":dict(Counter(r["previousCombined"]["status"] for r in rows)),
        "previousVsLocalizedChangedSources":[r["sample"] for r in rows if r["previousCombined"]["proposedFamily"]!=r["combined"]["family"]],
        "sourcesWithCandidateDecisionVariation":sum(not r["candidateConsistency"]["allCandidatesSameDecision"] for r in rows),
        "qrSeconds":sum(r["localizedMethods"]["localizedQR"]["seconds"] for r in rows),
        "chipSeconds":sum(r["localizedMethods"]["localizedChip"]["seconds"] for r in rows),
        "HSVPositiveCandidateCount":sum(r["colorSpaceEvidence"]["HSVPositiveCandidates"] for r in rows),
        "LABPositiveCandidateCount":sum(r["colorSpaceEvidence"]["LABPositiveCandidates"] for r in rows),
        "accuracy":None,"accuracyReason":"No owner-confirmed per-source label JSON supplied; visual calibration hypotheses are not ground truth",
    }
    report={"scope":"localized_chip_vs_qr_development_experiment","summary":summary,"searchRegion":search,
            "configuration":engine.CONFIG,"sources":rows,"totalSeconds":time.perf_counter()-began,
            "familyIdentifierPolicy":"wire means metallic SIM-like contact chip; no migration performed",
            "exactPrintedLayoutIdentification":False,"ownerLabelsAvailable":False,"operationalActivation":False}
    assert args.annotation.read_bytes()==annotation_bytes
    assert all(sha(args.input/name)==h for name,h in source_hashes.items())
    assert all(sha(Path(path))==h for path,h in candidate_hashes.items())
    assert all(sha(Path.cwd()/path)==h for path,h in before.items())
    assert sha(Path(__file__).with_name("detectors.py"))==json.loads((root/"algorithm-and-search-freeze.json").read_text())["detectorSha256"]
    report["integrity"]={"allOriginalsAndCandidatesUnchanged":True,"existingFieldAnnotationUnchanged":True,
                         "normalizationAndOperationalSourcesUnchanged":True,"noOCR":True,"noQRDecode":True}
    dump(root/"localized-results.json",report)
    shutil.copyfile(Path(__file__).with_name("controls.js"),root/"controls.js")
    render(root,report)
    # Separate synthetic UI fixture prevents accidental labeling of real cards.
    test=private(root/"browser-test");shutil.copyfile(Path(__file__).with_name("controls.js"),test/"controls.js")
    fixture=[]
    for i,family in enumerate(("wire","qr"),1):
        sample="synthetic-"+str(i);folder=private(test/sample);asset=private(folder/"SYNTHETIC-E-1")
        picture=Image.new("RGB",(410,340),"#e2eef9")
        ImageDraw.Draw(picture).text((20,30),"SYNTHETIC CHIP / QR REVIEW",fill="black")
        for filename in ("search-region.png","detected-evidence.png","mask-hsv.png","mask-lab.png","mask-union.png","common-search-thumb.jpg","normalized-thumb.jpg"):
            picture.save(asset/filename)
        picture.save(folder/"original-thumb.jpg");picture.save(folder/"original.jpg")
        decision=engine.decision(family=="qr",family=="wire")
        fixture.append({"sample":sample,"sourceFilename":sample+".jpg","sourceSha256":sha(folder/"original.jpg"),
            "detectedSideEvidence":"rear_evidence","uprightOrientationEstablished":True,"candidateCount":1,
            "normalizationStatus":"experimental_candidates","combined":decision,"primaryCandidateId":"SYNTHETIC-E-1",
            "previousCombined":{"proposedFamily":"unknown","status":"Unknown"},"localizedMethods":{},
            "candidateConsistency":{},"colorSpaceEvidence":{},"candidates":[],
            "visualAssets":[{"folder":sample+"/SYNTHETIC-E-1","candidateId":"SYNTHETIC-E-1","candidateFamilyDecision":decision}]})
    render(test,{**report,"sources":fixture,"summary":{**summary,"uniqueSources":2}})
    dump(root/"source-code-hashes.json",{p.name:sha(p) for p in Path(__file__).parent.iterdir() if p.suffix in (".py",".js",".md")})
    print(json.dumps({"complete":True,"summary":summary,"report":str(root/"index.html")}),flush=True)


if __name__=="__main__":main()
