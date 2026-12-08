"""Reproduce the isolated real-card classification experiment, never OCR."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path,value):
    with path.open("x",encoding="utf-8") as file:
        json.dump(value,file,ensure_ascii=False,indent=2,allow_nan=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--experiment",required=True,type=Path)
    p.add_argument("--input",required=True,type=Path)
    p.add_argument("--annotation",required=True,type=Path)
    p.add_argument("--deps",required=True,type=Path)
    p.add_argument("--references",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    sys.path.insert(0,str(args.deps))
    sys.path.insert(0,str(Path.cwd()))
    import cv2
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont
    from vehicle_ocr.windows import create_private_directory,check_private
    import classifier as engine
    from registry import DraftRegistry
    from review import render
    cv2.setNumThreads(1)
    cv2.setRNGSeed(20261207)

    def private(path):
        if path.exists():raise ValueError("Refusing to overwrite private experiment")
        create_private_directory(path);check_private(path);return path

    root=private(args.output.resolve())
    old=json.loads((args.experiment/"comparison.json").read_text(encoding="utf-8"))
    annotation_bytes=args.annotation.read_bytes()
    annotation=json.loads(annotation_bytes)
    assert len(old["records"])==15
    before={str(p.relative_to(Path.cwd())):digest(p) for p in (Path.cwd()/"vehicle_ocr").rglob("*") if p.is_file() and p.suffix in (".py",".json")}
    source_hashes={r["filename"]:digest(args.input/r["filename"]) for r in old["records"]}
    assert all(source_hashes[r["filename"]]==r["sourceSha256"] for r in old["records"])
    candidate_hashes={str(args.experiment/r["folder"]/c["standardized"]["full"]):
                      digest(args.experiment/r["folder"]/c["standardized"]["full"]) for r in old["records"] for c in r["candidates"]}
    dump(root/"source-fingerprint-before.json",{"production":before,"sources":source_hashes,
                                              "candidates":candidate_hashes,"annotation":digest(args.annotation)})
    shutil.copyfile(args.annotation,root/"owner-annotation-unchanged.json")
    configuration={**engine.CONFIG,"inputDatasetRole":"development_not_independent_validation",
                   "normalizationConfiguration":old["configuration"],"ownerGroundTruthAvailable":False,
                   "prototypeLabels":"visual_hypotheses_pending_owner_confirmation"}
    dump(root/"configuration.json",configuration)
    reference_choices=json.loads(args.references.read_text(encoding="utf-8"))
    assert reference_choices["schemaVersion"]=="private-classification-reference-selections/1"
    prototypes={item["id"]:item for item in reference_choices["references"]}
    assert len(prototypes)==len(reference_choices["references"])
    dump(root/"reference-selections.json",reference_choices)
    banks,identities,registry_entries={}, {}, []
    for identifier,reference_choice in prototypes.items():
        family,sample,candidate_id=(reference_choice[k] for k in ("family","sourceSample","candidateId"))
        row=next(r for r in old["records"] if r["folder"]==sample)
        candidate=next(c for c in row["candidates"] if c["id"]==candidate_id)
        path=args.experiment/sample/candidate["standardized"]["full"]
        rgb=np.array(Image.open(path).convert("RGB"))
        small=engine.small_image(rgb)
        banks[identifier]=engine.build_bank(small)
        identities[identifier]={"id":identifier,"family":family}
        folder=private(root/(identifier+"-prototype"))
        shutil.copyfile(path,folder/"reference.png")
        for i,patch in enumerate(banks[identifier]):
            Image.fromarray(patch).save(folder/f"static-print-{i+1}.png")
        roi_binding=None
        if reference_choice.get("existingRoiAssociation"):
            assert digest(path)==annotation["canonicalImage"]["sha256"],"Cannot associate owner ROIs with another reference"
            roi_binding={"status":"proposed_association_only","originalTemplateId":annotation["templateId"],
                         "annotationFile":str(args.annotation),"annotationSha256":digest(args.annotation),
                         "canonicalReferenceSha256":annotation["canonicalImage"]["sha256"],
                         "referenceApproval":annotation["referenceApproval"],"coordinatesCopiedToOtherLayout":False}
        registry_entries.append({
            "id":identifier,"family":family,"version":"1","side":"back",
            "canonicalDimensions":[1600,1000],"canvasAspectRatio":1.6,"physicalAspectRatio":None,
            "compatibleNormalization":{"configuration":old["configuration"],
                                       "aspectPolicy":candidate["geometry"]["aspectPolicy"]},
            "classificationFeatures":["qr_geometry","nested_finder_triples","segmented_contact_pad","static_print_patches"],
            "referenceFeatureRegions":[{"kind":"static_printed_label_patch","region":r,"units":"image_fraction"}
                                       for r in engine.CONFIG["static_label_regions"]],
            "associatedFieldRoiConfiguration":roi_binding,
            "reference":{"sample":sample,"candidateId":candidate_id,"normalizedSha256":digest(path),
                         "file":str(folder/"reference.png")},
            "verificationStatus":"draft","operationalEnabled":False,
        })
    registry_data={"schemaVersion":"experimental-layout-registry/1","templates":registry_entries}
    registry=DraftRegistry(registry_data)
    dump(root/"draft-layout-registry.json",registry_data)

    def evidence_overlay(image,methods):
        out=image.copy();draw=ImageDraw.Draw(out);font=ImageFont.load_default(size=20)
        sx,sy=image.width/800,image.height/500
        colors={"A":"red","B":"#ed8b00","C":"#0062bb"}
        for method in "ABC":
            for evidence in methods[method]["supportingEvidence"]:
                color=colors[method]
                if "polygon" in evidence:
                    points=[(x*sx,y*sy) for x,y in evidence["polygon"]]
                    draw.line(points+points[:1],fill=color,width=4)
                rectangles=evidence.get("finderRectangles",[])
                if "rectangle" in evidence:rectangles=rectangles+[evidence["rectangle"]]
                for x,y,w,h in rectangles:
                    box=(round(x*sx),round(y*sy),round((x+w)*sx),round((y+h)*sy))
                    draw.rectangle(box,outline=color,width=3)
                    draw.text((box[0],max(0,box[1]-22)),method+" "+evidence["kind"],fill=color,font=font)
        return out

    rows=[];began=time.perf_counter()
    for number,source_row in enumerate(old["records"],1):
        folder=private(root/source_row["folder"])
        source=args.input/source_row["filename"]
        shutil.copyfile(source,folder/"original.jpg")
        original_display=args.experiment/source_row["folder"]/"original-display.png"
        with Image.open(original_display) as image:
            original=image.convert("RGB")
            thumb=original.copy();thumb.thumbnail((600,400));thumb.save(folder/"original-thumb.jpg",quality=88)
            raw_started=time.perf_counter()
            raw_qr=engine.qr_geometry(engine.small_image(np.array(original)))
            raw_seconds=time.perf_counter()-raw_started
        candidates=[]
        for c in source_row["candidates"]:
            path=args.experiment/source_row["folder"]/c["standardized"]["full"]
            with Image.open(path) as image:
                methods=engine.classify(np.array(image.convert("RGB")),source_row["side"],banks,identities,
                                        orientation_verified=c["orientationVerified"])
            candidates.append({"id":c["id"],"normalizationMethod":c["provenance"],
                               "orientationVerified":c["orientationVerified"],"normalizedSha256":digest(path),
                               "candidatePath":str(path),"methods":methods})
        aggregated={m:engine.aggregate([c["methods"] for c in candidates],m,source_row["side"],bool(candidates)) for m in "ABCD"}
        # E is the existing candidate selection, not a new normalization decision.
        selected=next((c for c in candidates if c["id"].startswith("E-")),candidates[0] if candidates else None)
        if source_row["folder"]==annotation["sourceProvenance"]["sample"]:
            selected=next(c for c in candidates if c["id"]==annotation["sourceProvenance"]["candidateId"])
        if selected:
            path=Path(selected["candidatePath"])
            shutil.copyfile(path,folder/"normalized.png")
            with Image.open(path) as image:
                evidence_overlay(image.convert("RGB"),selected["methods"]).save(folder/"visual-evidence.png")
                thumb=image.copy();thumb.thumbnail((600,375));thumb.save(folder/"normalized-thumb.jpg",quality=90)
            with Image.open(folder/"visual-evidence.png") as image:
                image.thumbnail((600,375));image.save(folder/"evidence-thumb.jpg",quality=90)
        statuses={m:Counter(c["methods"][m]["status"] for c in candidates) for m in "ABCD"}
        signatures={m:Counter(c["methods"][m]["status"]+":"+c["methods"][m]["proposedFamily"] for c in candidates) for m in "ABCD"}
        rows.append({
            "sample":source_row["folder"],"sourceFilename":source_row["filename"],
            "sourceSha256":source_row["sourceSha256"],"detectedSide":source_row["side"],
            "normalizationStatus":"experimental_candidates" if candidates else "Normalization failed",
            "operationalBaselineStatus":source_row["baseline"]["status"],
            "operationalBaselineReason":source_row["baseline"].get("reason"),
            "originalQRGeometryDiagnostic":raw_qr,"selectedCandidate":selected,
            "originalQRDiagnosticSeconds":raw_seconds,
            "methods":aggregated,"candidates":candidates,"candidateCount":len(candidates),
            "candidateStatusCounts":{m:dict(v) for m,v in statuses.items()},
            "candidateConsistency":{m:{"signatures":dict(v),"identicalResultsAcrossAllCandidates":len(v)<=1,
                                     "identifiedFamilies":sorted({c["methods"][m]["proposedFamily"] for c in candidates if c["methods"][m]["status"]=="Identified"})}
                                    for m,v in signatures.items()},
            "secondsByMethod":{m:sum(c["methods"][m].get("secondsExclusive",0) for c in candidates) for m in "ABCD"},
        })
        dump(folder/"result.json",rows[-1])
        print(json.dumps({"completedSources":number,"totalSources":15,"candidates":len(candidates),
                          "combined":aggregated["D"]["status"]+":"+aggregated["D"]["proposedFamily"]}),flush=True)

    sensitivity=[]
    for identifier,entry in registry.entries.items():
        original=np.array(Image.open(entry["reference"]["file"]).convert("RGB"))
        height,width=original.shape[:2]
        variations={
            "reference_self":original,
            "shift_16x10":cv2.warpAffine(original,np.float32([[1,0,16],[0,1,10]]),(width,height),borderValue=(255,255,255)),
            "darker":np.uint8(original.astype(float)*.65),
            "blur_9":cv2.GaussianBlur(original,(9,9),0),
            "half_resolution":cv2.resize(original,(width//2,height//2)),
        }
        for name,image in variations.items():
            sensitivity.append({"reference":identifier,"variation":name,
                                "methods":engine.classify(image,"back",banks,identities)})
    dump(root/"reference-sensitivity.json",sensitivity)
    summary={}
    for m in "ABCD":
        classified=[r["methods"][m] for r in rows]
        summary[m]={"uniqueSources":len(rows),"candidateEvaluations":sum(r["candidateCount"] for r in rows),
                    "statusCounts":dict(Counter(r["status"] for r in classified)),
                    "proposedFamilyCounts":dict(Counter(r["proposedFamily"] for r in classified)),
                    "secondsExclusive":sum(r["secondsByMethod"][m] for r in rows),
                    "secondsDependencyInclusive":sum(sum(r["secondsByMethod"].values()) if m=="D" else r["secondsByMethod"][m] for r in rows),
                    "candidateSourcesWithMoreThanOneResult":sum(not r["candidateConsistency"][m]["identicalResultsAcrossAllCandidates"] for r in rows)}
    same=0;disagreements=[]
    for row in rows:
        signatures={(row["methods"][m]["status"],row["methods"][m]["proposedFamily"]) for m in "ABCD"}
        if len(signatures)==1:same+=1
        else:disagreements.append(row["sample"])
    ref=next(r for r in rows if r["sample"]==annotation["sourceProvenance"]["sample"])
    exact_reference=ref["selectedCandidate"]["methods"]
    associated=next(e for e in registry_entries if e["associatedFieldRoiConfiguration"] is not None)
    association={"originalAnnotationFile":str(args.annotation),"annotationSha256":digest(args.annotation),
                 "originalTemplateId":annotation["templateId"],"proposedTemplateId":associated["id"],
                 "proposedFamily":associated["family"],
                 "basis":"Provisional visual feature family and static-print prototype; exact-reference and other-candidate detector results must be reviewed separately",
                 "classificationAtExactAnnotatedReference":exact_reference,
                 "associationStatus":"pending_owner_approval","originalReferenceApproval":annotation["referenceApproval"],
                 "sevenRectanglesAndFourAbsentFieldsPreserved":annotation["fields"],
                 "systemTypeOverlapPixels":4,"originalFileRenamedOrMigrated":False}
    dump(root/"proposed-roi-association.json",association)
    report={"scope":"development_experiment_no_accuracy_claim","sources":rows,"methodSummary":summary,
            "uniqueSourceImages":15,"suitableRearSourceImages":sum(r["detectedSide"]=="rear_evidence" and any(c["orientationVerified"] for c in r["candidates"]) for r in rows),
            "normalizationFailureSources":sum(not r["candidates"] for r in rows),
            "allMethodStatusAndFamilyAgreementSources":same,"methodDisagreementSources":disagreements,
            "candidateEvaluationsAreNotIndependentCards":True,"configuration":configuration,
            "roiAssociation":association,"registry":registry_data,
            "referenceRecommendations":[{"templateId":e["id"],"family":e["family"],"reference":e["reference"],
                                         "status":"provisional_visual_reference_pending_owner_family_layout_approval"} for e in registry_entries],
            "observedVariantWarnings":["Colored/stamped header region on sample-009 differs from the clean prototype; possible overlay or additional printed variant, owner to distinguish",
                                       "Color differences alone are not new layouts; ambiguous crops/rotations do not establish variants"],
            "totalSeconds":time.perf_counter()-began,"accuracy":None,"operationalActivation":False}
    assert args.annotation.read_bytes()==annotation_bytes
    assert annotation["canonicalImage"]["sha256"]==digest(Path(ref["selectedCandidate"]["candidatePath"]))
    assert before=={str(p.relative_to(Path.cwd())):digest(p) for p in (Path.cwd()/"vehicle_ocr").rglob("*") if p.is_file() and p.suffix in (".py",".json")}
    assert all(digest(Path(path))==h for path,h in candidate_hashes.items())
    assert all(digest(args.input/name)==h for name,h in source_hashes.items())
    frozen=json.loads((Path.cwd()/"docs/quality/recognition-v2-implementation-freeze.json").read_text())
    assert all(digest(Path.cwd()/p)==h for p,h in frozen["files"].items())
    report["integrity"]={"annotationUnchanged":True,"allSevenRectanglesAndFourAbsentFieldsUnchanged":True,
                         "originalSourcesUnchanged":True,"allExistingCandidatePNGsUnchanged":True,
                         "productionSourcesAndRegistriesUnchanged":True,"frozenV2HashesVerified":len(frozen["files"]),
                         "noOCR":True,"noQRDecode":True,"noNormalizationRerun":True}
    dump(root/"classification-results.json",report)
    shutil.copyfile(Path(__file__).with_name("review-controls.js"),root/"review-controls.js")
    render(root,report)
    # Separate synthetic UI fixture: owner confirmation tests never label real cards.
    test=private(root/"browser-test")
    shutil.copyfile(Path(__file__).with_name("review-controls.js"),test/"review-controls.js")
    test_sources=[]
    for i,family in enumerate(("wire","qr"),1):
        sample="synthetic-"+str(i);folder=private(test/sample)
        image=Image.new("RGB",(800,500),"#e5f1fb")
        ImageDraw.Draw(image).text((40,40),"SYNTHETIC CLASSIFICATION REVIEW UI - "+family,fill="black")
        for name in ("normalized.png","visual-evidence.png","original.jpg","original-thumb.jpg","normalized-thumb.jpg","evidence-thumb.jpg"):
            image.save(folder/name)
        methods={m:engine.result(m,"back",family,"rear-"+family+"-candidate-v1","Identified") for m in "ABCD"}
        test_sources.append({"sample":sample,"sourceFilename":sample+".jpg","sourceSha256":digest(folder/"original.jpg"),
            "detectedSide":"back","normalizationStatus":"experimental_candidates","candidateCount":1,
            "selectedCandidate":{"id":"SYNTHETIC-E-1"},"methods":methods,"candidates":[]})
        ref_folder=private(test/("rear-"+family+"-candidate-v1-prototype"))
        image.save(ref_folder/"reference.png")
    test_report={"sources":test_sources,"methodSummary":summary,
                 "roiAssociation":{"originalTemplateId":"synthetic","annotationSha256":"synthetic",
                                   "proposedTemplateId":"rear-qr-candidate-v1","proposedFamily":"qr"},
                 "referenceRecommendations":report["referenceRecommendations"],"observedVariantWarnings":["Synthetic UI test only"]}
    render(test,test_report)
    dump(root/"experiment-source-hashes.json",{p.name:digest(p) for p in Path(__file__).parent.glob("*.py")})
    print(json.dumps({"complete":True,"uniqueSources":15,"summary":summary,"report":str(root/"index.html"),
                      "integrity":report["integrity"]}),flush=True)


if __name__=="__main__":
    main()
