"""Reproduce the local fixed-geometry texture experiment."""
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


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("prior", "normalization", "input", "annotation", "deps", "output"):
        parser.add_argument("--"+opt, type=Path, required=True)
    args = parser.parse_args()
    sys.path[:0] = [str(args.deps), str(Path.cwd())]
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw
    from vehicle_ocr.windows import create_private_directory, check_private
    from texture_features import GROUPS, combine, locate, measure, predict, training_for
    from texture_review import render

    cv2.setNumThreads(1)
    started = time.perf_counter()
    prior = load(args.prior)
    comparison_path = args.normalization/"comparison.json"
    norm = load(comparison_path)
    assert prior["searchRegion"]["pixelXYWH"] == [90,250,410,340]
    assert prior["searchRegion"]["normalizedXYWH"] == [.05625,.25,.25625,.34]
    assert prior["searchRegion"]["canonicalDimensions"] == [1600,1000]
    records = {r["folder"]:r for r in norm["records"]}
    hashes = {p:sha(p) for p in (args.prior, args.annotation, comparison_path)}
    for manifest in ("recognition-v2-implementation-freeze.json","recognition-v2-baseline-freeze.json"):
        hashes.update({Path(p):h for p,h in load(Path("docs/quality")/manifest)["files"].items()})
    root = args.output.resolve()
    if root.exists():
        raise ValueError("Choose a fresh output directory")
    create_private_directory(root)
    check_private(root)
    rows = []
    paths = {}
    crops = {}
    for old in prior["sources"]:
        sample = old["sample"]
        record = records[sample]
        source = args.input/old["sourceFilename"]
        hashes[source] = old["sourceSha256"]
        label = old["combined"]["family"] if old["combined"]["family"] in {"wire","qr"} else None
        row = {"sample":sample, "sha256":old["sourceSha256"], "filename":old["sourceFilename"],
               "label":label, "previous":old["combined"]["decision"], "primary":old["primaryCandidateId"],
               "rear":old["sideEstablished"], "upright":old["uprightOrientationEstablished"],
               "candidates":{}, "sourceElapsedSeconds":0.}
        start = time.perf_counter()
        for item in record["candidates"]:
            key = item["id"]
            original = next(c for c in old["candidates"] if c["id"] == key)
            path = args.normalization/sample/item["standardized"]["full"]
            hashes[path] = original["normalizedSha256"]
            paths[sample,key] = path
            with Image.open(path) as image:
                assert image.size == (1600,1000)
                patch = np.asarray(image.convert("RGB").crop((90,250,500,590)))
            gray = cv2.cvtColor(patch, cv2.COLOR_RGB2GRAY)
            if key == row["primary"]:
                crops[sample] = patch
            begin = time.perf_counter()
            obj = locate(gray)
            candidate = {"orientationVerified":item["orientationVerified"], "objectXYWHInSearch":obj,
                         "localizeSeconds":time.perf_counter()-begin,
                         "full":measure(gray)[0], "object":None,
                         "qrFinders":bool(original["localized"]["qr"]["finderTriples"]),
                         "chipColorGeometry":original["localized"]["chip"]["positive"]}
            if obj:
                x,y,w,h = obj
                candidate["object"] = measure(gray[y:y+h,x:x+w])[0]
            row["candidates"][key] = candidate
        row["sourceElapsedSeconds"] = time.perf_counter()-start
        rows.append(row)
    assert len(rows) == len({r["sha256"] for r in rows}) == 15
    assert sum(len(row["candidates"]) for row in rows) == 194
    assert Counter(row["label"] for row in rows if row["label"]) == {"wire":4,"qr":3}
    approaches = ("full", "object")
    group_sets = {**{group:group for group in GROUPS}, "E":GROUPS,
                  **{"E-"+g:GROUPS.replace(g,"") for g in GROUPS}}
    models = {}
    for mode in approaches:
        models[mode] = [(r["sha256"],r["label"],r["candidates"][r["primary"]][mode]["features"])
                        for r in rows if r["label"] and r["candidates"][r["primary"]][mode]]

    def decisions(features, training, candidate):
        output = {}
        for name, groups in group_sets.items():
            start = time.perf_counter()
            result = predict(features, training, groups)
            output[name] = {**result, "seconds":time.perf_counter()-start}
        start = time.perf_counter()
        output["F"] = combine(output["E"],candidate["qrFinders"],candidate["chipColorGeometry"])
        output["F"]["seconds"] = time.perf_counter()-start
        return output

    def gate(result, eligible):
        if not eligible and result["decision"] in {"wire","qr"}:
            return {"decision":"Ambiguous","reason":"Rear side or upright orientation unresolved"}
        return {k:v for k,v in result.items() if k != "seconds"}

    for row in rows:
        for mode in approaches:
            training = training_for(models[mode],row["sha256"])
            for candidate in row["candidates"].values():
                measured = candidate[mode]
                candidate.setdefault("decisions", {})[mode] = decisions(
                    measured["features"] if measured else None,training,candidate)
        row["sourceDecisions"] = {}
        row["consistency"] = {}
        row["methodSeconds"] = {}
        for mode in approaches:
            primary = row["candidates"].get(row["primary"])
            row["sourceDecisions"][mode] = {
                name: gate(primary["decisions"][mode][name],row["rear"] and primary["orientationVerified"])
                if primary else {"decision":"Normalization failed","reason":"No existing candidate"}
                for name in (*group_sets,"F")
            }
            row["consistency"][mode] = {name:dict(Counter(
                c["decisions"][mode][name]["decision"] for c in row["candidates"].values()))
                for name in (*group_sets,"F")}
            row["methodSeconds"][mode] = {name:sum(
                c["decisions"][mode][name]["seconds"] +
                (sum(c[mode]["seconds"][g] for g in group_sets.get(name,GROUPS)) if c[mode] else 0) +
                (c["localizeSeconds"] if mode=="object" else 0) +
                (c["decisions"][mode]["E"]["seconds"] if name=="F" else 0)
                for c in row["candidates"].values()) for name in (*group_sets,"F")}
    fields = ("edge_density","lbp_nonuniform","fft_high","component_count")
    separation = {}
    for mode in approaches:
        separation[mode] = {k:[{"family":family,"value":features[k],"source":next(
            r["sample"] for r in rows if r["sha256"]==digest)} for digest,family,features in models[mode]]
            for k in fields}
    summary = {}
    for mode in approaches:
        summary[mode] = {}
        for name in (*group_sets,"F"):
            proposals = [(r,r["sourceDecisions"][mode][name]["decision"]) for r in rows]
            summary[mode][name] = {
                "counts":dict(Counter(pred for _,pred in proposals)),
                "correct":sum(pred==r["label"] for r,pred in proposals if r["label"]),
                "wrong":[r["sample"] for r,pred in proposals if r["label"] and pred in {"qr","wire"} and pred!=r["label"]],
                "lost":[r["sample"] for r,pred in proposals if r["label"] and pred!=r["label"]],
                "new":[r["sample"] for r,pred in proposals if not r["label"] and pred in {"qr","wire"}],
                "variableSources":sum(len(r["consistency"][mode][name])>1 for r in rows),
                "seconds":sum(r["methodSeconds"][mode][name] for r in rows),
            }
    stability = []
    for row in rows:
        if not row["label"]:
            continue
        rgb = crops[row["sample"]]
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        h,w = gray.shape
        half = cv2.resize(gray,(w//2,h//2),interpolation=cv2.INTER_AREA)
        variants = {
            "brightness":np.uint8(np.clip(gray.astype(float)+22,0,255)),
            "contrast":np.uint8(np.clip((gray.astype(float)-128)*.72+128,0,255)),
            "blur":cv2.GaussianBlur(gray,(7,7),1.6),
            "scaling":cv2.resize(half,(w,h),interpolation=cv2.INTER_LINEAR),
            "color_removed":cv2.cvtColor(cv2.cvtColor(gray,cv2.COLOR_GRAY2RGB),cv2.COLOR_RGB2GRAY),
            "displacement":cv2.warpAffine(gray,np.float32([[1,0,8],[0,1,-6]]),(w,h),borderMode=cv2.BORDER_REFLECT),
        }
        for name,image in variants.items():
            obj=locate(image)
            for mode in approaches:
                patch=image
                if mode=="object":
                    if obj:
                        x,y,ow,oh=obj
                        patch=image[y:y+oh,x:x+ow]
                    else:
                        patch=None
                features=measure(patch)[0]["features"] if patch is not None else None
                output={method:predict(features,training_for(models[mode],row["sha256"]),groups)["decision"]
                        for method,groups in group_sets.items()}
                stability.append({"source":row["sample"],"variant":name,"mode":mode,"decisions":output})

    for row in rows:
        if not row["primary"]:
            continue
        folder = root/row["sample"]
        folder.mkdir()
        card = Image.open(paths[row["sample"],row["primary"]]).convert("RGB")
        draw = ImageDraw.Draw(card)
        draw.rectangle((90,250,499,589),outline="#006bfc",width=5)
        rgb = crops[row["sample"]]
        obj = row["candidates"][row["primary"]]["objectXYWHInSearch"]
        if obj:
            x,y,w,h=obj
            draw.rectangle((90+x,250+y,90+x+w-1,250+y+h-1),outline="#00b46b",width=4)
        card.thumbnail((800,500))
        card.save(folder/"card.jpg",quality=90)
        for mode in approaches:
            patch=rgb
            if mode=="object":
                if not obj:
                    continue
                patch=rgb[y:y+h,x:x+w]
            Image.fromarray(patch).save(folder/(mode+"-rgb.png"))
            _, maps=measure(cv2.cvtColor(patch,cv2.COLOR_RGB2GRAY),True)
            for name,image in maps.items():
                Image.fromarray(image).save(folder/(mode+"-"+name+".png"))
    assert all(sha(path)==digest for path,digest in hashes.items())
    report={"sources":rows,"summary":summary,"separation":separation,"stability":stability,
            "ownerLabels":7,"candidateCount":194,"elapsedSeconds":time.perf_counter()-started,
            "fingerprintsChecked":len(hashes),"operational":False}
    write(root/"texture-results.json",report)
    shutil.copyfile(Path(__file__).with_name("TEXTURE-BENCHMARK.md"),root/"protocol.md")
    render(root,report)
    print(json.dumps({"summary":summary,"seconds":report["elapsedSeconds"]}),flush=True)


if __name__ == "__main__":
    main()
