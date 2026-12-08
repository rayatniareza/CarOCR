"""Synthetic evidence/geometry checks. Never uses private fields or QR payloads."""
import argparse
from pathlib import Path
import sys
import unittest

p=argparse.ArgumentParser();p.add_argument("--deps",required=True)
args,remaining=p.parse_known_args();sys.path.insert(0,args.deps)
sys.path.insert(0,str(Path(__file__).parent))
import cv2
import numpy as np
import detectors as d


def chip_fixture(color=(218,174,79),grid=True):
    image=np.full((340,410,3),(185,205,190),np.uint8)
    cv2.rectangle(image,(105,70),(300,240),color,-1)
    if grid:
        for y in (122,184):cv2.line(image,(110,y),(295,y),(50,45,38),4)
        cv2.line(image,(200,75),(200,235),(50,45,38),4)
    return image


class DetectorTests(unittest.TestCase):
    def test_synthetic_local_qr_geometry_no_decode(self):
        symbol=cv2.QRCodeEncoder_create().encode("SYNTHETIC LOCAL DETECTOR FIXTURE")
        symbol=cv2.copyMakeBorder(symbol,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
        symbol=cv2.resize(symbol,(240,240),interpolation=cv2.INTER_NEAREST)
        image=np.full((340,410,3),235,np.uint8);image[45:285,80:320]=cv2.cvtColor(symbol,cv2.COLOR_GRAY2RGB)
        result=d.qr_detect(image)
        self.assertTrue(result["positive"]);self.assertFalse(result["payloadDecoded"])

    def test_chip_requires_color_and_actual_internal_divisions(self):
        result,_=d.chip_detect(chip_fixture())
        self.assertTrue(result["positive"])
        self.assertEqual(d.decision(False,result["positive"])["family"],"wire")

    def test_plain_yellow_rectangle_is_not_chip(self):
        result,_=d.chip_detect(chip_fixture(grid=False))
        self.assertFalse(result["positive"])

    def test_gold_region_with_printed_logo_is_not_chip(self):
        image=chip_fixture(grid=False)
        cv2.putText(image,"LOGO",(119,170),cv2.FONT_HERSHEY_SIMPLEX,.9,(25,25,25),2)
        result,_=d.chip_detect(image)
        self.assertFalse(result["positive"])

    def test_barcode_and_plain_square_are_not_qr(self):
        image=np.full((340,410,3),240,np.uint8)
        for x in range(70,300,9):cv2.rectangle(image,(x,80),(x+3,250),(0,0,0),-1)
        self.assertFalse(d.qr_detect(image)["positive"])
        image[:]=240;cv2.rectangle(image,(90,80),(280,260),(0,0,0),4)
        self.assertFalse(d.qr_detect(image)["positive"])

    def test_colorless_grid_is_not_metal(self):
        result,_=d.chip_detect(chip_fixture((170,170,170)))
        self.assertFalse(result["positive"])

    def test_positive_conflict_abstains_and_absence_is_unknown(self):
        self.assertEqual(d.decision(True,True)["decision"],"Ambiguous")
        self.assertEqual(d.decision(False,False)["decision"],"Unknown")
        self.assertEqual(d.decision(False,False)["family"],"unknown")
        self.assertEqual(d.decision(True,False)["family"],"qr")

    def test_crop_coordinates_are_canonical_and_exact(self):
        image=np.arange(1000*1600*3,dtype=np.uint8).reshape(1000,1600,3)
        crop,edges=d.crop_region(image,[.05625,.25,.25625,.34])
        self.assertEqual(edges,[90,250,500,590])
        self.assertTrue(np.array_equal(crop,image[250:590,90:500]))

    def test_invalid_region_rejected_not_clamped(self):
        image=np.zeros((100,100,3),np.uint8)
        with self.assertRaises(ValueError):d.crop_region(image,[-.1,0,.4,.4])

    def test_candidate_conflict_and_unknown_side(self):
        def candidate(qr,chip,verified=True):
            return {"orientationVerified":verified,"localized":{"combined":d.decision(qr,chip)}}
        self.assertEqual(d.aggregate([candidate(True,False),candidate(False,True)],True,True)["decision"],"Ambiguous")
        self.assertEqual(d.aggregate([candidate(True,False)],False,True)["family"],"unknown")
        self.assertEqual(d.aggregate([],True,True)["decision"],"Normalization failed")

    def test_reflection_and_white_balance_probes_do_not_mutate_input(self):
        image=chip_fixture();before=image.copy()
        altered=np.clip(image.astype(float)*np.array([1.08,.96,.90]),0,255).astype(np.uint8)
        result,_=d.chip_detect(altered)
        self.assertTrue(result["positive"]);self.assertTrue(np.array_equal(image,before))


if __name__=="__main__":unittest.main(argv=[sys.argv[0]]+remaining)
