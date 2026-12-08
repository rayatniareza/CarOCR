"""Experimental visual layout classifiers. No OCR, decoding or operational imports."""
import math
import time
import cv2
import numpy as np

STATUSES = ("Identified", "Ambiguous", "Unknown", "Unsupported", "Normalization failed")
CONFIG = {
    "working_width": 800, "qr_payload_decoding": False,
    "contact_hsv_low": [8, 35, 40], "contact_hsv_high": [45, 255, 255],
    "contact_min_horizontal_segments": 2, "contact_min_vertical_segments": 2,
    "matching_threshold": .55, "matching_margin": .08, "matching_min_regions": 2,
    "static_label_regions": [[.745,.04,.855,.18],[.745,.24,.855,.43],[.745,.62,.855,.83]],
    "match_translation_fraction": .08,
    "scores_are": "uncalibrated_measurements_not_probabilities",
}


def result(method, side, family="unknown", layout=None, status="Unknown", support=None,
           contradiction=None, scores=None, reason="Insufficient positive visual evidence"):
    return {"detectedSide": side, "proposedFamily": family, "proposedLayoutId": layout,
            "method": method, "supportingEvidence": support or [],
            "contradictoryEvidence": contradiction or [], "rawScores": scores or {},
            "status": status, "reason": reason}


def small_image(rgb):
    h, w = rgb.shape[:2]
    return cv2.resize(rgb, (800, round(800*h/w)), interpolation=cv2.INTER_AREA)


def qr_geometry(rgb):
    """OpenCV geometry only. Intentionally never call any decode API."""
    detector = cv2.QRCodeDetector()
    points = []
    for mode in ("gray", "clahe"):
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        if mode == "clahe":
            gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8)).apply(gray)
        ok, detected = detector.detectMulti(gray)
        if ok and detected is not None:
            points = [p.tolist() for p in detected]
            break
        ok, detected = detector.detect(gray)
        if ok and detected is not None:
            points = [p.tolist() for p in detected.reshape(-1,4,2)]
            break
    valid = []
    h,w = rgb.shape[:2]
    for point in points:
        q = np.float32(point)
        area = abs(cv2.contourArea(q))
        lengths = np.linalg.norm(np.roll(q,-1,axis=0)-q,axis=1)
        if min(lengths) >= 8 and max(lengths)/min(lengths) < 2.5 and area/(w*h) >= .0002:
            valid.append({"kind":"opencv_qr_geometry", "polygon":point,
                          "centerFraction":(q.mean(axis=0)/np.array([w,h])).tolist(),
                          "areaFraction":float(area/(w*h)), "payloadDecoded":False})
    return valid


def finder_geometry(rgb):
    """Independent nested-square triple detector, not QR contents."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    _,binary = cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)
    contours,hierarchy = cv2.findContours(binary,cv2.RETR_TREE,cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        return []
    candidates = []
    for i,contour in enumerate(contours):
        area = abs(cv2.contourArea(contour))
        if not 10 <= area <= rgb.shape[0]*rgb.shape[1]*.03:
            continue
        polygon = cv2.approxPolyDP(contour,.06*cv2.arcLength(contour,True),True)
        x,y,w,h = cv2.boundingRect(contour)
        if len(polygon)!=4 or not .65 < w/h < 1.5:
            continue
        child=hierarchy[0][i][2]
        grandchild=hierarchy[0][child][2] if child>=0 else -1
        if grandchild<0:
            continue
        child_area=abs(cv2.contourArea(contours[child]))
        inner_area=abs(cv2.contourArea(contours[grandchild]))
        if not (.25 < child_area/area < .9 and .08 < inner_area/area < .55):
            continue
        center=[x+w/2,y+h/2]
        if all(np.linalg.norm(np.array(center)-np.array(c["center"]))>max(w,h) for c in candidates):
            candidates.append({"center":center,"size":math.sqrt(area),"rectangle":[x,y,w,h]})
    triples=[]
    import itertools
    for triple in itertools.combinations(candidates[:35],3):
        sizes=[p["size"] for p in triple]
        if max(sizes)/min(sizes)>1.65:
            continue
        centers=np.float32([p["center"] for p in triple])
        distances=sorted(np.sum((centers[i]-centers[j])**2) for i,j in ((0,1),(0,2),(1,2)))
        if distances[0] < (min(sizes)*1.5)**2 or distances[1]/distances[0]>2.5:
            continue
        if abs((distances[0]+distances[1])/distances[2]-1) > .25:
            continue
        triples.append({"kind":"three_nested_square_finders","finderRectangles":[p["rectangle"] for p in triple],
                        "payloadDecoded":False})
        break
    return triples


def contact_features(rgb):
    """Positive segmented contact-pad motif; never inferred from QR absence."""
    hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)
    mask=cv2.inRange(hsv,np.array(CONFIG["contact_hsv_low"]),np.array(CONFIG["contact_hsv_high"]))
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
    contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    h,w=rgb.shape[:2]
    findings=[]
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    for contour in sorted(contours,key=cv2.contourArea,reverse=True)[:30]:
        x,y,bw,bh=cv2.boundingRect(contour)
        if not (.002 < bw*bh/(w*h) < .09 and .6 < bw/bh < 1.9 and
                .02*w < x < .45*w and .08*h < y < .75*h and bw>14 and bh>14):
            continue
        patch=gray[y:y+bh,x:x+bw]
        edges=cv2.Canny(patch,30,90)
        lines=cv2.HoughLinesP(edges,1,np.pi/180,8,minLineLength=max(7,min(bw,bh)*.22),maxLineGap=4)
        horizontal,vertical=[],[]
        if lines is not None:
            for x0,y0,x1,y1 in lines[:,0,:]:
                angle=abs(math.degrees(math.atan2(y1-y0,x1-x0)))
                if angle<18 or angle>162:
                    mid=(y0+y1)/2
                    if all(abs(mid-a)>max(3,bh*.08) for a in horizontal): horizontal.append(float(mid))
                if 72<angle<108:
                    mid=(x0+x1)/2
                    if all(abs(mid-a)>max(3,bw*.08) for a in vertical): vertical.append(float(mid))
        if len(horizontal)>=2 and len(vertical)>=2:
            findings.append({"kind":"colored_segmented_contact_pad_motif","rectangle":[x,y,bw,bh],
                             "horizontalBands":len(horizontal),"verticalBands":len(vertical),
                             "interpretation":"positive wire-family hypothesis; physical wire material not verified"})
    return findings


def build_bank(reference_rgb):
    gray=cv2.cvtColor(reference_rgb,cv2.COLOR_RGB2GRAY)
    edge=cv2.Canny(gray,40,120)
    h,w=gray.shape
    return [edge[round(y0*h):round(y1*h),round(x0*w):round(x1*w)].copy()
            for x0,y0,x1,y1 in CONFIG["static_label_regions"]]


def match_banks(rgb,banks):
    edge=cv2.Canny(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),40,120)
    h,w=edge.shape
    measurements={}
    for family,bank in banks.items():
        scores=[]
        regions=[]
        for rectangle,patch in zip(CONFIG["static_label_regions"],bank):
            x0,y0,x1,y1=rectangle
            dx,dy=round(w*.08),round(h*.08)
            left,top=max(0,round(x0*w)-dx),max(0,round(y0*h)-dy)
            right,bottom=min(w,round(x1*w)+dx),min(h,round(y1*h)+dy)
            search=edge[top:bottom,left:right]
            if patch.shape[0]>search.shape[0] or patch.shape[1]>search.shape[1] or np.std(patch)<1:
                scores.append(0.0);continue
            matches=cv2.matchTemplate(search,patch,cv2.TM_CCOEFF_NORMED)
            _,score,_,location=cv2.minMaxLoc(matches)
            scores.append(float(score))
            regions.append({"kind":"static_printed_label_patch","rectangle":[left+location[0],top+location[1],patch.shape[1],patch.shape[0]],
                            "rawNCC":float(score),"family":family})
        measurements[family]={"regionScores":scores,"median":float(np.median(scores)),
                              "regionsAboveThreshold":sum(s>=CONFIG["matching_threshold"] for s in scores),
                              "regions":regions}
    return measurements


def decide(method,side,evidence,scores=None,layout=None):
    positive={family:items for family,items in evidence.items() if items}
    support=[item for items in positive.values() for item in items]
    if len(positive)>1:
        return result(method,side,status="Ambiguous",support=support,
                      contradiction=["Positive family evidence disagrees: "+", ".join(sorted(positive))],
                      scores=scores,reason="Contradictory positive evidence; variant or false detection possible")
    if positive:
        family=next(iter(positive))
        return result(method,side,family,layout,status="Identified",support=support,scores=scores,
                      reason="Provisional positive visual evidence; owner ground truth pending")
    return result(method,side,scores=scores)


def classify(rgb,side,banks,layout_ids,normalized=True,orientation_verified=True):
    if not normalized:
        return {m:result(m,side,status="Normalization failed",reason="No geometrically usable normalized candidate") for m in "ABCD"}
    if side=="front":
        return {m:result(m,side,status="Unsupported",reason="Only rear layouts are investigated") for m in "ABCD"}
    image=small_image(rgb)
    results,times={},{}
    start=time.perf_counter();a=qr_geometry(image)
    times["A"]=time.perf_counter()-start
    results["A"]=decide("A",side,{"qr":a},scores={"qrGeometryCount":len(a)})
    start=time.perf_counter();finders=finder_geometry(image);contacts=contact_features(image)
    times["B"]=time.perf_counter()-start
    results["B"]=decide("B",side,{"qr":finders,"wire":contacts},
                        scores={"qrFinderTriples":len(finders),"contactMotifs":len(contacts)})
    start=time.perf_counter();matches=match_banks(image,banks)
    ranked=sorted(matches,key=lambda k:matches[k]["median"],reverse=True)
    best=ranked[0] if ranked else None
    margin=matches[best]["median"]-matches[ranked[1]]["median"] if len(ranked)>1 else 0
    positive = best if best and matches[best]["regionsAboveThreshold"]>=2 and margin>=CONFIG["matching_margin"] else None
    times["C"]=time.perf_counter()-start
    identity=layout_ids.get(positive,{}) if positive else {}
    family=identity.get("family",positive) if isinstance(identity,dict) else positive
    evidence={family:matches[positive]["regions"]} if positive else {}
    c=decide("C",side,evidence,scores={"layouts":matches,"winningMargin":margin},
             layout=identity.get("id") if positive and isinstance(identity,dict) else None)
    results["C"]=c
    start=time.perf_counter()
    merged={"qr":list(a)+list(finders),"wire":list(contacts)}
    if positive: merged.setdefault(family,[]).extend(matches[positive]["regions"])
    d=decide("D",side,merged,scores={"A":results["A"]["rawScores"],"B":results["B"]["rawScores"],
                                  "CWinningMargin":margin})
    # Family evidence does not establish a specific printed layout.
    if d["status"]=="Identified" and c["status"]=="Identified" and d["proposedFamily"]==c["proposedFamily"]:
        d["proposedLayoutId"]=c["proposedLayoutId"]
    times["D"]=time.perf_counter()-start
    results["D"]=d
    for key,value in results.items():
        value["secondsExclusive"]=times[key]
        value["secondsDependencyInclusive"]=sum(times.values()) if key=="D" else times[key]
        value["candidateOrientationVerified"]=orientation_verified
        if side not in ("back","rear_evidence") or not orientation_verified:
            value.update(status="Ambiguous" if value["supportingEvidence"] else "Unknown",
                         proposedLayoutId=None,reason="Family clues only; rear side or upright candidate orientation not established")
    return results


def aggregate(candidates,method,side,normalized=True):
    if not normalized:
        return result(method,side,status="Normalization failed",reason="No existing candidate")
    rows=[c[method] for c in candidates]
    identified=[r for r in rows if r["status"]=="Identified"]
    families={r["proposedFamily"] for r in identified}
    if len(families)>1 or any(r["status"]=="Ambiguous" and r["contradictoryEvidence"] for r in rows):
        return result(method,side,status="Ambiguous",contradiction=["Normalized candidates disagree"],
                      scores={"candidateFamilies":sorted(families)},reason="Within-source candidate inconsistency")
    if len(families)==1:
        family=next(iter(families))
        layouts={r["proposedLayoutId"] for r in identified if r["proposedLayoutId"]}
        return result(method,side,family,next(iter(layouts)) if len(layouts)==1 else None,status="Identified",
                      support=[{"kind":"candidate_consensus","identifiedCandidates":len(identified),"evaluatedCandidates":len(rows)}],
                      scores={"candidateStatusCounts":{s:sum(r["status"]==s for r in rows) for s in STATUSES}},
                      reason="Provisional family consensus across positive candidates; abstentions retained separately")
    if rows and all(r["status"]=="Unsupported" for r in rows):
        return result(method,side,status="Unsupported",reason="Unsupported side")
    if any(r["status"]=="Ambiguous" for r in rows):
        return result(method,side,status="Ambiguous",reason="Side/orientation or evidence unresolved")
    return result(method,side)
