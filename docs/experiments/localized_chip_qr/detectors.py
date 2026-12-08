"""Localized QR/contact-chip evidence. Family `wire` retains its existing ID."""
import itertools
import math
import time
import cv2
import numpy as np

CONFIG = {
    "qr_scales": [1.0, 1.5, 2.0],
    "qr_gray_variants": ["gray", "clahe", "otsu", "adaptive"],
    "qr_min_contrast": 35, "qr_min_two_axis_transitions": 6,
    "chip_hsv_low": [0, 10, 35], "chip_hsv_high": [45, 255, 255],
    "chip_lab_min_a": 122, "chip_lab_min_b": 130, "chip_lab_border_offset": 2,
    "chip_min_color_fraction": .20, "chip_min_area_fraction": .025,
    "chip_max_area_fraction": .65, "chip_aspect_bounds": [.65, 1.85],
    "chip_min_internal_horizontal_bands": 2, "chip_min_internal_vertical_bands": 1,
    "chip_max_internal_horizontal_bands": 7, "chip_max_internal_vertical_bands": 6,
    "chip_min_divider_intersections": 2, "chip_min_internal_contrast": 16,
    "chip_min_divider_length_fraction": .15, "chip_min_horizontal_band_span": .25,
    "thresholdStatus": "observed_development_thresholds_not_calibrated_probabilities",
    "payloadDecoding": False, "operationalActivation": False,
}


def crop_region(rgb, rectangle):
    h,w=rgb.shape[:2]
    x,y,rw,rh=rectangle
    edges=[round(x*w),round(y*h),round((x+rw)*w),round((y+rh)*h)]
    if not (0<=edges[0]<edges[2]<=w and 0<=edges[1]<edges[3]<=h):
        raise ValueError("Invalid classification-only search region")
    return rgb[edges[1]:edges[3],edges[0]:edges[2]].copy(),edges


def texture(gray):
    contrast=float(np.percentile(gray,90)-np.percentile(gray,10))
    _,binary=cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
    if min(binary.shape)<8:return {"contrast":contrast,"twoAxisTransitions":[0.,0.],"blackFraction":0.}
    inner=binary[max(1,gray.shape[0]//12):-max(1,gray.shape[0]//12),
                 max(1,gray.shape[1]//12):-max(1,gray.shape[1]//12)]
    rows=np.count_nonzero(inner[:,1:]!=inner[:,:-1],axis=1)
    cols=np.count_nonzero(inner[1:,:]!=inner[:-1,:],axis=0)
    return {"contrast":contrast,"twoAxisTransitions":[float(np.median(rows)),float(np.median(cols))],
            "blackFraction":float(np.mean(inner==0))}


def nested_finders(gray):
    _,binary=cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
    contours,hierarchy=cv2.findContours(binary,cv2.RETR_TREE,cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:return [],[]
    finders=[]
    for i,c in enumerate(contours):
        area=abs(cv2.contourArea(c))
        if not 16<=area<=gray.size*.16:continue
        poly=cv2.approxPolyDP(c,.055*cv2.arcLength(c,True),True)
        x,y,w,h=cv2.boundingRect(c)
        if len(poly)!=4 or not cv2.isContourConvex(poly) or not .6<w/h<1.65:continue
        child=hierarchy[0][i][2];inner=hierarchy[0][child][2] if child>=0 else -1
        if inner<0:continue
        child_area=abs(cv2.contourArea(contours[child]));inner_area=abs(cv2.contourArea(contours[inner]))
        if not (.2<child_area/area<.9 and .06<inner_area/area<.6):continue
        center=np.array([x+w/2,y+h/2])
        cx,cy,cw,ch=cv2.boundingRect(contours[child])
        ix,iy,iw,ih=cv2.boundingRect(contours[inner])
        if max(np.linalg.norm(center-np.array([cx+cw/2,cy+ch/2])),
               np.linalg.norm(center-np.array([ix+iw/2,iy+ih/2])))>max(w,h)*.22:continue
        if any(np.linalg.norm(center-np.array(f["center"]))<max(w,h)*.8 for f in finders):continue
        finders.append({"rectangle":[x,y,w,h],"center":center.tolist(),"size":math.sqrt(area)})
    triples=[]
    for triple in itertools.combinations(finders[:30],3):
        sizes=[f["size"] for f in triple]
        if max(sizes)/min(sizes)>1.8:continue
        pts=np.array([f["center"] for f in triple])
        distances=sorted(float(np.sum((pts[i]-pts[j])**2)) for i,j in ((0,1),(0,2),(1,2)))
        if distances[0]<(min(sizes)*1.5)**2 or distances[1]/distances[0]>2.5:continue
        if abs((distances[0]+distances[1])/distances[2]-1)>.25:continue
        x0=min(f["rectangle"][0] for f in triple);y0=min(f["rectangle"][1] for f in triple)
        x1=max(f["rectangle"][0]+f["rectangle"][2] for f in triple)
        y1=max(f["rectangle"][1]+f["rectangle"][3] for f in triple)
        triples.append({"finderRectangles":[f["rectangle"] for f in triple],"boundingRectangle":[x0,y0,x1-x0,y1-y0]})
        break
    return finders,triples


def qr_detect(rgb):
    started=time.perf_counter()
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    detector=cv2.QRCodeDetector()
    variants={"gray":gray,"clahe":cv2.createCLAHE(clipLimit=2.,tileGridSize=(6,6)).apply(gray)}
    variants["otsu"]=cv2.threshold(variants["clahe"],0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
    variants["adaptive"]=cv2.adaptiveThreshold(variants["clahe"],255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,31,5)
    findings=[];attempts=0;rejected=[];all_finders=[];triple_records=[]
    for name in CONFIG["qr_gray_variants"]:
        finders,triples=nested_finders(variants[name])
        if len(finders)>len(all_finders):all_finders=finders
        for triple in triples:
            x,y,w,h=triple["boundingRectangle"]
            metrics=texture(gray[y:y+h,x:x+w])
            if metrics["contrast"]>=CONFIG["qr_min_contrast"] and min(metrics["twoAxisTransitions"])>=CONFIG["qr_min_two_axis_transitions"]:
                triple_records.append({**triple,"variant":name,"texture":metrics})
        for scale in CONFIG["qr_scales"]:
            scaled=cv2.resize(variants[name],None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC)
            # Quiet-zone padding changes only the diagnostic detector input,
            # never the normalized source, stored crop or output geometry.
            border=16
            diagnostic=cv2.copyMakeBorder(scaled,border,border,border,border,cv2.BORDER_CONSTANT,value=255)
            attempts+=1
            ok,points=detector.detect(diagnostic)
            if not ok or points is None:continue
            q=(points.reshape(4,2)-border)/scale
            if np.any(q<0) or np.any(q[:,0]>=gray.shape[1]) or np.any(q[:,1]>=gray.shape[0]):continue
            lengths=np.linalg.norm(np.roll(q,-1,axis=0)-q,axis=1)
            if min(lengths)<12 or max(lengths)/min(lengths)>1.8:continue
            x,y,w,h=cv2.boundingRect(q.astype(np.float32))
            right=min(gray.shape[1],x+w);bottom=min(gray.shape[0],y+h)
            metrics=texture(gray[y:bottom,x:right])
            valid=metrics["contrast"]>=CONFIG["qr_min_contrast"] and min(metrics["twoAxisTransitions"])>=CONFIG["qr_min_two_axis_transitions"] and .12<metrics["blackFraction"]<.88
            if not valid:
                rejected.append({"variant":name,"scale":scale,"reason":"QR-like geometry lacks sufficient two-dimensional matrix texture","texture":metrics})
                continue
            findings.append({"kind":"opencv_local_qr_geometry","polygon":q.tolist(),"variant":name,"scale":scale,"texture":metrics})
            break
        if findings:break
    positive=bool(findings or triple_records)
    return {"positive":positive,"geometry":findings,"finderTriples":triple_records,
            "finderCandidates":all_finders,"rejectedGeometry":rejected,"attempts":attempts,
            "seconds":time.perf_counter()-started,"payloadDecoded":False,
            "reason":"Positive local QR geometry/finder and matrix evidence" if positive else "No sufficient local QR evidence"}


def metallic_masks(rgb):
    hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV);lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB)
    hsv_mask=cv2.inRange(hsv,np.array(CONFIG["chip_hsv_low"]),np.array(CONFIG["chip_hsv_high"]))
    border=np.concatenate([lab[:12,:,:].reshape(-1,3),lab[-12:,:,:].reshape(-1,3),
                           lab[:,:12,:].reshape(-1,3),lab[:,-12:,:].reshape(-1,3)])
    reference=np.median(border,axis=0)
    amin=max(CONFIG["chip_lab_min_a"],reference[1]+CONFIG["chip_lab_border_offset"])
    bmin=max(CONFIG["chip_lab_min_b"],reference[2]+CONFIG["chip_lab_border_offset"])
    lab_mask=np.uint8((lab[:,:,0]>30)&(lab[:,:,1]>=amin)&(lab[:,:,2]>=bmin))*255
    return {"HSV":hsv_mask,"LAB":lab_mask,"union":cv2.bitwise_or(hsv_mask,lab_mask)},{"borderLabMedian":reference.tolist(),"labMinimumAB":[float(amin),float(bmin)]}


def internal_contact_geometry(gray):
    h,w=gray.shape
    if min(w,h)<24:return {"positive":False,"horizontalBands":0,"verticalBands":0,"intersections":0,"lines":[]}
    enhanced=cv2.createCLAHE(clipLimit=2.,tileGridSize=(4,4)).apply(gray)
    edge=cv2.Canny(enhanced,30,90)
    minlen=max(8,int(min(w,h)*CONFIG["chip_min_divider_length_fraction"]))
    lines=cv2.HoughLinesP(edge,1,np.pi/180,max(6,int(min(w,h)*.05)),minLineLength=minlen,maxLineGap=max(4,int(min(w,h)*.08)))
    horizontals=[];verticals=[];kept=[]
    if lines is not None:
        for x0,y0,x1,y1 in lines[:,0,:]:
            angle=abs(math.degrees(math.atan2(y1-y0,x1-x0)))
            if angle<22 or angle>158:
                mid=(y0+y1)/2
                if .14*h<mid<.86*h and all(abs(mid-a)>max(3,h*.10) for a in horizontals):
                    horizontals.append(float(mid));kept.append([int(x0),int(y0),int(x1),int(y1),"horizontal"])
            if 68<angle<112:
                mid=(x0+x1)/2
                if .14*w<mid<.86*w and all(abs(mid-a)>max(3,w*.10) for a in verticals):
                    verticals.append(float(mid));kept.append([int(x0),int(y0),int(x1),int(y1),"vertical"])
    intersections=0
    for a in kept:
        if a[4]!="horizontal":continue
        for b in kept:
            if b[4]!="vertical":continue
            ix=(b[0]+b[2])/2;iy=(a[1]+a[3])/2
            if min(a[0],a[2])-w*.10<=ix<=max(a[0],a[2])+w*.10 and min(b[1],b[3])-h*.10<=iy<=max(b[1],b[3])+h*.10:
                intersections+=1
    metrics=texture(gray)
    divider_contrast=float(np.percentile(gray,98)-np.percentile(gray,2))
    band_span=(max(horizontals)-min(horizontals))/h if len(horizontals)>1 else 0.
    positive=(2<=len(horizontals)<=7 and 1<=len(verticals)<=6 and intersections>=2 and divider_contrast>=16
              and band_span>=CONFIG["chip_min_horizontal_band_span"] and not min(metrics["twoAxisTransitions"])>7)
    return {"positive":positive,"horizontalBands":len(horizontals),"verticalBands":len(verticals),
            "intersections":intersections,"lines":kept,"texture":metrics,"dividerContrast":divider_contrast,"horizontalBandSpanFraction":band_span}


def chip_detect(rgb):
    started=time.perf_counter();gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    masks,adaptation=metallic_masks(rgb)
    _,dark=cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
    proposals={**masks,"dark_contour_with_color_support":dark}
    candidates=[];seen=[]
    for name,mask in proposals.items():
        connected=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
        contours,_=cv2.findContours(connected,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        for contour in sorted(contours,key=cv2.contourArea,reverse=True)[:12]:
            x,y,w,h=cv2.boundingRect(contour);area=abs(cv2.contourArea(contour))
            if not (.025<=w*h/gray.size<=.65 and .65<=w/h<=1.85 and area/(w*h)>.45 and min(w,h)>=24):continue
            if any(max(abs(x-b[0]),abs(y-b[1]),abs(w-b[2]),abs(h-b[3]))<5 for b in seen):continue
            seen.append([x,y,w,h])
            patch=gray[y:y+h,x:x+w]
            fractions={key:float(np.mean(mask[y:y+h,x:x+w]>0)) for key,mask in masks.items()}
            geometry=internal_contact_geometry(patch)
            color_ok=fractions["union"]>=CONFIG["chip_min_color_fraction"]
            accepted=color_ok and geometry["positive"]
            candidates.append({"rectangle":[x,y,w,h],"contour":contour.reshape(-1,2).tolist(),"proposalMethod":name,
                               "colorFractions":fractions,"contactGeometry":geometry,"positive":accepted,
                               "reason":"Metallic color plus internal contact-pad geometry" if accepted else
                                        "Insufficient metallic color" if not color_ok else "No sufficient internal contact divisions"})
    positive=any(c["positive"] for c in candidates)
    return {"positive":positive,"candidates":candidates,"adaptation":adaptation,
            "maskCoverage":{key:float(np.mean(mask>0)) for key,mask in masks.items()},
            "seconds":time.perf_counter()-started,
            "reason":"Positive SIM-like contact chip evidence" if positive else "No sufficient metallic contact-chip evidence"},masks


def decision(qr_positive,chip_positive):
    if qr_positive and chip_positive:return {"family":"unknown","decision":"Ambiguous","reason":"Both localized detectors have positive evidence"}
    if qr_positive:return {"family":"qr","decision":"QR-type","reason":"Positive localized QR evidence"}
    if chip_positive:return {"family":"wire","decision":"Chip / wire-type","reason":"Positive metallic color and contact-pad divisions"}
    return {"family":"unknown","decision":"Unknown","reason":"Neither localized detector has sufficient evidence"}


def evaluate(rgb,rectangle):
    local,edges=crop_region(rgb,rectangle)
    qr=qr_detect(local);chip,masks=chip_detect(local)
    return {"qr":qr,"chip":chip,"combined":decision(qr["positive"],chip["positive"]),
            "searchPixelEdges":edges,"exactPrintedLayoutId":None},local,masks


def aggregate(candidates,side_established,orientation_established):
    usable=[c for c in candidates if c["orientationVerified"]]
    if not usable:
        usable=candidates
    positives={c["localized"]["combined"]["family"] for c in usable if c["localized"]["combined"]["family"]!="unknown"}
    conflicts=any(c["localized"]["combined"]["decision"]=="Ambiguous" for c in usable)
    if not candidates:return {"family":"unknown","decision":"Normalization failed","reason":"No existing normalized candidate"}
    if len(positives)>1 or conflicts:
        result={"family":"unknown","decision":"Ambiguous","reason":"Contradictory positive evidence within/across normalized candidates"}
    elif positives:
        family=next(iter(positives));result={"family":family,"decision":"QR-type" if family=="qr" else "Chip / wire-type",
                                          "reason":"Consistent positive local evidence; abstaining candidates retained in metadata"}
    else:result={"family":"unknown","decision":"Unknown","reason":"No sufficient localized positive evidence"}
    if not side_established or not orientation_established:
        result={**result,"familyClue":result["family"],"family":"unknown",
                "decision":"Ambiguous" if positives or conflicts else "Unknown",
                "reason":"Rear side/upright orientation unresolved; local clues not promoted to confirmed family"}
    return result
