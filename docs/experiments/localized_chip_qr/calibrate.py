"""Observed local feature proposals and color statistics; no OCR or decoding."""
import argparse
import json
from pathlib import Path
import sys


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--experiment",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--deps",required=True,type=Path)
    args=p.parse_args()
    sys.path.insert(0,str(args.deps));sys.path.insert(0,str(Path.cwd()))
    import cv2
    import numpy as np
    from PIL import Image,ImageDraw,ImageFilter
    from vehicle_ocr.windows import create_private_directory,check_private
    if args.output.exists():raise ValueError("Fresh calibration directory required")
    create_private_directory(args.output);check_private(args.output)
    old=json.loads((args.experiment/"comparison.json").read_text(encoding="utf-8"))
    rows=[];sheet=Image.new("RGB",(1000,15*215),"#eee");draw=ImageDraw.Draw(sheet)
    # Broad exploration envelope follows the owner's approximate position. The
    # final search window will be derived from observed feature extents below.
    exploratory=(50,130,650,730)
    for index,row in enumerate(old["records"]):
        candidate=next((c for c in row["candidates"] if c["method"]=="E"),None)
        if not candidate:continue
        image=Image.open(args.experiment/row["folder"]/candidate["standardized"]["full"]).convert("RGB")
        patch=np.array(image.crop(exploratory));hsv=cv2.cvtColor(patch,cv2.COLOR_RGB2HSV);lab=cv2.cvtColor(patch,cv2.COLOR_RGB2LAB)
        masks={"broad_warm_color":cv2.inRange(hsv,np.array([5,15,40]),np.array([50,255,255]))}
        gray=cv2.cvtColor(patch,cv2.COLOR_RGB2GRAY)
        _,dark=cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
        masks["dense_dark_graphic"]=dark
        findings=[]
        for kind,mask in masks.items():
            connected=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
            contours,_=cv2.findContours(connected,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
            for contour in sorted(contours,key=cv2.contourArea,reverse=True)[:12]:
                x,y,w,h=cv2.boundingRect(contour)
                area=cv2.contourArea(contour)
                if not 1200<area<160000 or not .55<w/h<1.8:continue
                chosen=np.zeros(mask.shape,np.uint8);cv2.drawContours(chosen,[contour],-1,255,-1)
                colored=(chosen>0)&(mask>0)
                def quantiles(channel):
                    return np.percentile(channel[colored],[5,25,50,75,95]).tolist() if np.any(colored) else []
                findings.append({"kind":kind,"rectangle":[x+exploratory[0],y+exploratory[1],w,h],
                                 "contourArea":float(area),"fill":float(area/(w*h)),
                                 "hsvQuantiles":[quantiles(hsv[:,:,i]) for i in range(3)],
                                 "labQuantiles":[quantiles(lab[:,:,i]) for i in range(3)]})
        rows.append({"sample":row["folder"],"candidate":candidate["id"],
                     "orientationVerified":candidate["orientationVerified"],"proposals":findings})
        # Redacted whole card keeps gross feature location; no readable values.
        redacted=image.resize((100,63)).filter(ImageFilter.GaussianBlur(2.5)).resize((480,300))
        redacted.thumbnail((480,190));sheet.paste(redacted,(5,index*215+20))
        local=Image.fromarray(patch).resize((60,60)).filter(ImageFilter.GaussianBlur(1.3)).resize((190,190))
        sheet.paste(local,(550,index*215+20))
        draw.text((5,index*215+2),row["folder"]+" / "+candidate["id"],fill="black")
    sheet.save(args.output/"redacted-location-sheet.png")
    with (args.output/"observed-feature-proposals.json").open("x",encoding="utf-8") as file:
        json.dump({"exploratoryEnvelopePixelEdges":exploratory,"records":rows},file,indent=2)
    for row in rows:
        if row["sample"] in ("sample-002","sample-003","sample-008","sample-011","sample-014"):
            print(json.dumps(row))


if __name__=="__main__":main()
