"""Synthetic-only classification/registry tests; no private images or OCR."""
import argparse
import copy
import json
from pathlib import Path
import sys
import unittest
import tempfile

p=argparse.ArgumentParser()
p.add_argument("--deps",required=True)
args,remaining=p.parse_known_args()
sys.path.insert(0,args.deps)
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(Path.cwd()))
import cv2
import numpy as np
import classifier as c
from registry import DraftRegistry


class ClassificationTests(unittest.TestCase):
    def test_qr_geometry_without_decoding(self):
        symbol=cv2.QRCodeEncoder_create().encode("SYNTHETIC CLASSIFIER FIXTURE")
        symbol=cv2.copyMakeBorder(symbol,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
        symbol=cv2.resize(symbol,(264,264),interpolation=cv2.INTER_NEAREST)
        image=np.full((500,800,3),255,np.uint8)
        image[100:364,60:324]=cv2.cvtColor(symbol,cv2.COLOR_GRAY2RGB)
        self.assertTrue(c.qr_geometry(image))
        self.assertTrue(c.finder_geometry(image))
        self.assertTrue(all(not e["payloadDecoded"] for e in c.qr_geometry(image)))

    def test_positive_segmented_contact_motif(self):
        image=np.full((500,800,3),230,np.uint8)
        cv2.rectangle(image,(70,140),(170,225),(210,160,50),-1)
        for x in (74,115,165):cv2.line(image,(x,145),(x,220),(20,20,20),2)
        for y in (145,175,205,220):cv2.line(image,(75,y),(165,y),(20,20,20),2)
        evidence=c.contact_features(image)
        self.assertTrue(evidence)
        self.assertEqual(c.decide("B","back",{"wire":evidence})["proposedFamily"],"wire")

    def test_qr_absence_never_means_wire(self):
        self.assertEqual(c.decide("A","back",{})["proposedFamily"],"unknown")
        self.assertEqual(c.decide("A","back",{})["status"],"Unknown")

    def test_barcode_and_plain_square_are_not_qr(self):
        image=np.full((500,800,3),255,np.uint8)
        for x in range(500,700,7):cv2.rectangle(image,(x,80),(x+2,300),(0,0,0),-1)
        cv2.rectangle(image,(60,120),(200,260),(0,0,0),3)
        self.assertFalse(c.qr_geometry(image))
        self.assertFalse(c.finder_geometry(image))

    def test_conflict_abstains(self):
        r=c.decide("D","back",{"qr":[{"kind":"qr"}],"wire":[{"kind":"contact"}]})
        self.assertEqual(r["status"],"Ambiguous")
        self.assertEqual(r["proposedFamily"],"unknown")
        self.assertTrue(r["contradictoryEvidence"])

    def test_missing_blurred_evidence_unknown(self):
        image=cv2.GaussianBlur(np.full((500,800,3),170,np.uint8),(51,51),0)
        result=c.classify(image,"back",{}, {})
        self.assertTrue(all(r["status"]=="Unknown" for r in result.values()))

    def test_unsupported_side_and_normalization_failure(self):
        image=np.zeros((100,100,3),np.uint8)
        self.assertEqual(c.classify(image,"front",{}, {})["D"]["status"],"Unsupported")
        self.assertEqual(c.classify(image,"back",{}, {},normalized=False)["D"]["status"],"Normalization failed")

    def test_unverified_side_or_orientation_cannot_identify_layout(self):
        r=c.decide("B","unknown",{"wire":[{"kind":"contact"}]})
        # Full classify gate separately controls side and orientation.
        image=np.zeros((500,800,3),np.uint8)
        actual=c.classify(image,"unknown",{}, {},orientation_verified=False)
        self.assertTrue(all(row["status"]!="Identified" and row["proposedLayoutId"] is None for row in actual.values()))

    def test_candidate_aggregation_no_independent_card_count(self):
        wire=c.result("D","back","wire",status="Identified")
        qr=c.result("D","back","qr",status="Identified")
        self.assertEqual(c.aggregate([{"D":wire},{"D":qr}],"D","back")["status"],"Ambiguous")
        self.assertEqual(c.aggregate([{"D":wire}]*5,"D","back")["proposedFamily"],"wire")
        self.assertEqual(c.aggregate([],"D","back",False)["status"],"Normalization failed")

    def test_fixed_region_matching_and_translation(self):
        rng=np.random.default_rng(42)
        reference=rng.integers(0,256,(500,800,3),dtype=np.uint8)
        bank=c.build_bank(reference)
        shifted=cv2.warpAffine(reference,np.float32([[1,0,12],[0,1,7]]),(800,500),borderValue=(255,255,255))
        measurements=c.match_banks(shifted,{"wire":bank})
        self.assertGreater(measurements["wire"]["median"],.9)
        self.assertEqual(measurements["wire"]["regionsAboveThreshold"],3)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.entry={"id":"rear-qr-candidate-v1","family":"qr","side":"back","version":"1",
                    "canonicalDimensions":[1600,1000],"canvasAspectRatio":1.6,
                    "verificationStatus":"draft","operationalEnabled":False}

    def test_lookup_and_unknown_layout(self):
        registry=DraftRegistry({"schemaVersion":"experimental-layout-registry/1","templates":[self.entry]})
        self.assertEqual(registry.lookup(self.entry["id"])["family"],"qr")
        self.assertIsNone(registry.lookup("unknown"))
        self.assertEqual(len(registry.candidates("back")),1)

    def test_new_family_without_classifier_branch_changes(self):
        other={**self.entry,"id":"rear-additional-variant-v1","family":"additional"}
        registry=DraftRegistry({"schemaVersion":"experimental-layout-registry/1","templates":[self.entry,other]})
        self.assertEqual(len(registry.candidates("back")),2)
        proposal=c.decide("D","back",{"additional":[{"kind":"future_registered_feature"}]})
        self.assertEqual(proposal["proposedFamily"],"additional")

    def test_unverified_activation_prevented(self):
        registry=DraftRegistry({"schemaVersion":"experimental-layout-registry/1","templates":[self.entry]})
        with self.assertRaises(PermissionError):registry.lookup(self.entry["id"],operational=True)
        with self.assertRaises(ValueError):
            DraftRegistry({"schemaVersion":"experimental-layout-registry/1",
                           "templates":[{**self.entry,"operationalEnabled":True}]})

    def test_duplicate_and_aspect_validation(self):
        for entries in ([self.entry,self.entry],[{**self.entry,"canvasAspectRatio":1.5}]):
            with self.assertRaises(ValueError):
                DraftRegistry({"schemaVersion":"experimental-layout-registry/1","templates":entries})


class OperationalRegistryRegressionTests(unittest.TestCase):
    def test_existing_default_does_not_advertise_real_support(self):
        from vehicle_ocr.templates import TemplateRegistry
        self.assertEqual(TemplateRegistry().templates,[])

    def test_existing_synthetic_registry_and_canonical_schema_unchanged(self):
        from vehicle_ocr.templates import TemplateRegistry
        from vehicle_ocr.validation import ALL_FIELDS
        registry=TemplateRegistry("vehicle_ocr/templates/synthetic-v2.json")
        self.assertGreater(len(registry.templates),0)
        self.assertTrue(all(set(t["fields"])<=set(ALL_FIELDS) for t in registry.templates))

    def test_existing_registry_still_requires_real_reference_approval(self):
        from vehicle_ocr.templates import TemplateRegistry
        data=json.loads(Path("vehicle_ocr/templates/synthetic-v1.json").read_text(encoding="utf-8"))
        data["templates"][0]["kind"]="real"
        data["templates"][0]["approvedReference"]=False
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            path=Path(directory)/"registry.json"
            path.write_text(json.dumps(data),encoding="utf-8")
            with self.assertRaises(ValueError):TemplateRegistry(path)


if __name__=="__main__":
    unittest.main(argv=[sys.argv[0]]+remaining)
