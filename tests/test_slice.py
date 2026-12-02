import base64
from http.client import HTTPConnection
import io
import json
import os
from pathlib import Path
import tempfile
from threading import Thread
import unittest

from PIL import Image, ImageDraw, ImageFont

from vehicle_ocr.api import Server, ROOT
from vehicle_ocr.ocr import Tesseract, parse_tsv
from vehicle_ocr.store import Store

TOKEN = "synthetic_test_token_not_a_secret_1"


def fixture():
    image = Image.new("RGB", (850, 220), "white")
    ImageDraw.Draw(image).text((40, 70), "SYNTHETIC TEST", fill="black",
                               font=ImageFont.load_default(size=72))
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


class FixtureRecognizer:
    def recognize(self, image):
        with Image.open(io.BytesIO(image)) as decoded:
            assert decoded.format == "PNG" and decoded.mode == "RGB"
        return {"rawText": "SYNTHETIC TEST", "tokens": [], "calibratedConfidence": None}


class SliceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "results"
        self.store = Store(self.path)

    def start(self, recognizer):
        self.server = Server(0, TOKEN, self.store, recognizer)
        thread = Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path=ROOT, payload=None, token=TOKEN):
        headers = {"Authorization": "Bearer " + token}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode()
        conn = HTTPConnection("127.0.0.1", self.server.server_port, timeout=50)
        try:
            conn.request(method, path, body, headers)
            response = conn.getresponse()
            return response.status, json.loads(response.read()), response.getheader("Cache-Control")
        finally:
            conn.close()

    @staticmethod
    def upload(data=None, media="image/png"):
        return {"contentType": media, "data": base64.b64encode(fixture() if data is None else data).decode()}

    def test_upload_persist_and_delete(self):
        self.start(FixtureRecognizer())
        status, result, cache = self.request("POST", payload={"front": self.upload()})
        self.assertEqual((status, cache), (201, "no-store"))
        self.assertEqual(result["sides"]["front"]["recognition"]["rawText"], "SYNTHETIC TEST")
        self.assertIsNone(result["sides"]["front"]["image"]["detectedSide"])
        self.assertEqual(result["fields"]["vin"]["status"], "uncertain")
        self.assertEqual(result["fields"]["chassis_number"]["status"], "not_submitted")
        identifier = result["documentId"]
        self.assertEqual(Store(self.path).get(identifier), result)
        route = ROOT + "/" + identifier
        self.assertEqual(self.request("GET", route, token="bad")[0], 401)
        self.assertEqual(self.request("GET", route)[:2], (200, result))
        self.assertEqual(self.request("DELETE", route)[0], 200)
        self.assertEqual(self.request("GET", route)[0], 404)

    def test_back_and_paired(self):
        self.start(FixtureRecognizer())
        back = self.upload()
        status, result, _ = self.request("POST", payload={"back": back})
        self.assertEqual(status, 201)
        self.assertEqual(result["fields"]["vin"]["status"], "not_submitted")
        status, result, _ = self.request("POST", payload={"back": back, "front": self.upload()})
        self.assertEqual(status, 201)
        self.assertEqual(set(result["sides"]), {"front", "back"})
        self.assertEqual(result["crossChecks"], [])
        self.assertIsNone(result["fields"]["chassis_number"]["normalizedCandidate"])

    def test_input_errors(self):
        self.start(FixtureRecognizer())
        self.assertEqual(self.request("POST", payload={}, token="invalid")[0], 401)
        self.assertEqual(self.request("POST", payload={})[:2], (400, {"error": "invalid_submission"}))
        self.assertEqual(self.request("POST", payload={"front": self.upload(media="image/jpeg")})[0], 415)
        self.assertEqual(self.request("POST", payload={"front": self.upload(fixture()[:28])})[0], 422)
        self.assertEqual(self.request("POST", payload={"front": self.upload(b"x" * (5 * 1024**2 + 1))})[0], 413)

    @unittest.skipUnless(os.environ.get("RUN_REAL_OCR") == "1", "set RUN_REAL_OCR=1 to exercise local fas+eng")
    def test_real_tesseract_http(self):
        engine = Tesseract(tessdata=os.environ.get("OCR_TESSDATA"))
        self.start(engine)
        status, result, _ = self.request("POST", payload={"front": self.upload()})
        self.assertEqual(status, 201)
        evidence = result["sides"]["front"]["recognition"]
        self.assertIn("SYNTHETIC", evidence["rawText"])
        self.assertEqual(set(evidence["modelVersion"]), {"fas", "eng"})
        self.assertTrue(evidence["rawTsv"].startswith("level\t"))
        self.assertEqual(self.store.get(result["documentId"]), result)


class AdapterTests(unittest.TestCase):
    def test_windows_tsv_line_endings(self):
        header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"
        row = "5\t1\t2\t1\t1\t1\t9\t8\t7\t6\t85.25\tSYNTHETIC"
        self.assertEqual(parse_tsv(header + "\r\n" + row + "\r\n"),
                         parse_tsv(header + "\n" + row + "\n"))

    def test_tsv_keeps_order_score_and_geometry(self):
        header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"
        tokens = parse_tsv(header + "\n5\t1\t2\t1\t1\t1\t9\t8\t7\t6\t85.25\tآزمون\n")
        self.assertEqual(tokens, [{"text": "آزمون", "box": [9, 8, 7, 6],
                                  "rawScore": 85.25, "lineId": "1:2:1:1"}])
