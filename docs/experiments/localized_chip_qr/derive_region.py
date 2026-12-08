"""Derive the shared search rectangle from observed representative extents."""
import argparse
import json
import math
from pathlib import Path
import sys


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--calibration",required=True,type=Path)
    p.add_argument("--experiment",required=True,type=Path)
    p.add_argument("--deps",required=True,type=Path)
    args=p.parse_args()
    sys.path.insert(0,str(args.deps))
    import cv2
    import numpy as np
    from PIL import Image
    measured=json.loads((args.calibration/"observed-feature-proposals.json").read_text())
    old=json.loads((args.experiment/"comparison.json").read_text(encoding="utf-8"))
    representatives={"sample-002":"visible contact chip","sample-003":"visible contact chip",
                     "sample-014":"pale contact chip","sample-008":"matrix/QR appearance","sample-011":"annotated reference matrix/QR appearance"}
    observations=[]
    for sample,appearance in representatives.items():
        row=next(r for r in measured["records"] if r["sample"]==sample)
        proposal=max((v for v in row["proposals"] if v["kind"]=="dense_dark_graphic"),key=lambda v:v["contourArea"])
        x,y,w,h=proposal["rectangle"]
        record={"sample":sample,"candidateId":row["candidate"],"featureRectangle":[x,y,w,h],
                "visualAppearance":appearance,"ownerGroundTruth":False}
        if "chip" in appearance:
            source_row=next(r for r in old["records"] if r["folder"]==sample)
            c=next(c for c in source_row["candidates"] if c["id"]==row["candidate"])
            image=np.array(Image.open(args.experiment/sample/c["standardized"]["full"]).convert("RGB"))
            patch=image[y+int(h*.12):y+int(h*.88),x+int(w*.12):x+int(w*.88)]
            hsv=cv2.cvtColor(patch,cv2.COLOR_RGB2HSV);lab=cv2.cvtColor(patch,cv2.COLOR_RGB2LAB)
            # Lighter half suppresses dark contact dividers when describing metal.
            selection=lab[:,:,0]>=np.median(lab[:,:,0])
            record["metalHSVQuantiles"]=[np.percentile(hsv[:,:,i][selection],[5,50,95]).tolist() for i in range(3)]
            record["metalLABQuantiles"]=[np.percentile(lab[:,:,i][selection],[5,50,95]).tolist() for i in range(3)]
        observations.append(record)
    left=min(o["featureRectangle"][0] for o in observations)
    top=min(o["featureRectangle"][1] for o in observations)
    right=max(o["featureRectangle"][0]+o["featureRectangle"][2] for o in observations)
    bottom=max(o["featureRectangle"][1]+o["featureRectangle"][3] for o in observations)
    edges=[max(0,math.floor((left-48)/10)*10),max(0,math.floor((top-40)/10)*10),
           min(1600,math.ceil((right+48)/10)*10),min(1000,math.ceil((bottom+40)/10)*10)]
    x,y,x1,y1=edges
    config={"schemaVersion":"localized-chip-qr-search/1","purpose":"classification_only_not_field_roi",
            "canonicalDimensions":[1600,1000],"pixelXYWH":[x,y,x1-x,y1-y],
            "normalizedXYWH":[x/1600,y/1000,(x1-x)/1600,(y1-y)/1000],
            "derivation":{"observedUnionEdges":[left,top,right,bottom],"paddingPixels":[48,40],
                          "outwardRoundingPixels":10,"observations":observations},
            "thresholdRationale":"Low-saturation pale metal requires HSV S>=10; LAB offsets adapt to border tint. Warm color must be paired with actual internal contact dividing lines. Dense matrix texture is not contact-pad evidence.",
            "ownerApproval":"pending_visual_review","exactPrintedLayoutIdentification":False}
    with (args.calibration/"search-region.json").open("x",encoding="utf-8") as file:json.dump(config,file,indent=2)
    print(json.dumps(config))


if __name__=="__main__":main()
