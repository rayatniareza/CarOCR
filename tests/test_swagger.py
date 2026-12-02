from http.client import HTTPConnection
import io
import json
import os
import unittest

from PIL import Image

from tests import test_slice
from tests.test_slice import FixtureRecognizer, TOKEN, fixture
from vehicle_ocr.api import ROOT
from vehicle_ocr.ocr import Tesseract


class SwaggerTests(unittest.TestCase):
    # Reuse transport setup without inheriting the original test cases.
    setUp = test_slice.SliceTests.setUp

    def start(self, recognizer, assets=None):
        from threading import Thread
        from vehicle_ocr.api import Server

        self.server = Server(0, TOKEN, self.store, recognizer, assets)
        thread = Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, method, path, *, body=None, media=None, token=None, origin=None):
        headers = {}
        if media:
            headers["Content-Type"] = media
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if origin:
            headers["Origin"] = origin
        conn = HTTPConnection("127.0.0.1", self.server.server_port, timeout=50)
        try:
            conn.request(method, path, body, headers)
            res = conn.getresponse()
            return res.status, res.read(), dict(res.getheaders())
        finally:
            conn.close()

    def upload(self, parts, token=TOKEN, origin=None):
        boundary = "synthetic-integration-boundary"
        body = bytearray()
        for side, filename, media, image in parts:
            body.extend((f'--{boundary}\r\nContent-Disposition: form-data; name="{side}"; '
                         f'filename="{filename}"\r\nContent-Type: {media}\r\n\r\n').encode())
            body.extend(image)
            body.extend(b"\r\n")
        body.extend(f"--{boundary}--\r\n".encode())
        status, payload, headers = self.call(
            "POST", ROOT, body=body, media=f"multipart/form-data; boundary={boundary}",
            token=token, origin=origin)
        return status, json.loads(payload), headers

    def test_documentation_routes_and_schema(self):
        # Route fixture only: an installed distribution is checked separately.
        assets = self.path / "assets"
        assets.mkdir()
        (assets / "swagger-ui.css").write_text("/* route fixture */")
        (assets / "swagger-ui-bundle.js").write_text("/* route fixture */")
        self.start(FixtureRecognizer(), assets)
        status, page, headers = self.call("GET", "/docs")
        self.assertEqual(status, 200)
        self.assertIn(b"/docs/swagger-ui-bundle.js", page)
        self.assertIn("connect-src 'self'", headers["Content-Security-Policy"])
        for path in ("/docs/swagger-ui.css", "/docs/swagger-ui-bundle.js", "/docs/init.js"):
            self.assertEqual(self.call("GET", path)[0], 200)
        status, payload, _ = self.call("GET", "/openapi.json")
        self.assertEqual(status, 200)
        spec = json.loads(payload)
        self.assertEqual(spec["components"]["securitySchemes"]["bearerAuth"]["scheme"], "bearer")
        upload = spec["paths"][ROOT]["post"]["requestBody"]["content"]["multipart/form-data"]
        self.assertEqual({key: val["format"] for key, val in upload["schema"]["properties"].items()},
                         {"front": "binary", "back": "binary"})
        self.assertNotIn(TOKEN.encode(), page + payload)

    def test_upload_modes_and_response_shape(self):
        self.start(FixtureRecognizer())
        png = fixture()
        jpeg = io.BytesIO()
        with Image.open(io.BytesIO(png)) as image:
            image.save(jpeg, format="JPEG")
        front = ("front", "synthetic.png", "image/png", png)
        back = ("back", "synthetic.jpg", "image/jpeg", jpeg.getvalue())
        for parts in ([front], [back], [front, back],
                      [front, ("back", "", "application/octet-stream", b"")]):
            with self.subTest(sides=[part[0] for part in parts]):
                expected = {part[0] for part in parts if part[1]}
                status, result, headers = self.upload(
                    parts, origin=f"http://127.0.0.1:{self.server.server_port}")
                self.assertEqual(status, 201)
                self.assertEqual(headers["Cache-Control"], "no-store")
                self.assertEqual(result["status"], "needs_review")
                self.assertEqual(set(result["sides"]), expected)
                for side in expected:
                    evidence = result["sides"][side]
                    self.assertEqual(evidence["recognition"]["rawText"], "SYNTHETIC TEST")
                    self.assertIn("quality", evidence["image"])
                self.assertIsNone(result["fields"]["vin"]["assignment"]["calibratedConfidence"])
                self.assertEqual(result["fields"]["vin"]["validation"]["status"], "not_run")
                self.assertEqual(self.store.get(result["documentId"]), result)

    def test_auth_and_validation(self):
        self.start(FixtureRecognizer())
        png = fixture()
        part = ("front", "synthetic.png", "image/png", png)
        self.assertEqual(self.upload([part], token=None)[0], 401)
        self.assertEqual(self.upload([part], token="invalid")[0], 401)
        self.assertEqual(self.upload([part], origin="http://example.invalid")[0], 403)
        self.assertEqual(self.upload([part, part])[:2], (400, {"error": "invalid_or_duplicate_side"}))
        self.assertEqual(self.upload([("front", "", "application/octet-stream", b"")])[:2],
                         (400, {"error": "no_image_selected"}))
        self.assertEqual(self.upload([("front", "synthetic.gif", "image/gif", b"GIF89a")])[0], 415)
        self.assertEqual(self.upload([("front", "synthetic.png", "image/png", png[:20])])[0], 422)

    def test_utf8_filenames(self):
        self.start(FixtureRecognizer())
        for filename in ("کارت خودرو.png", "synthetic-🚗.png"):
            with self.subTest(filename=filename):
                status, result, _ = self.upload([("front", filename, "image/png", fixture())])
                self.assertEqual(status, 201)
                self.assertEqual(result["sides"]["front"]["recognition"]["rawText"], "SYNTHETIC TEST")

    def test_malformed_part_headers_still_rejected(self):
        self.start(FixtureRecognizer())
        for headers in (
            b'Content-Disposition: form-data; name="front"; filename="bad\xff.png"\r\n',
            b'Content-Disposition: form-data; name="front"; filename="a.png"; filename="b.png"\r\n',
            b'Content-Disposition: form-data; name="front"; filename="a.png"\r\n'
            b'Content-Disposition: form-data; name="back"; filename="b.png"\r\n',
            b'Content-Disposition: form-data; name="front"; filename="a.png"\r\n'
            b'Content-Transfer-Encoding: base64\r\n',
        ):
            with self.subTest(headers=headers):
                body = b"--test\r\n" + headers + b"Content-Type: image/png\r\n\r\n" + fixture() + b"\r\n--test--\r\n"
                status, payload, _ = self.call(
                    "POST", ROOT, body=body, media="multipart/form-data; boundary=test", token=TOKEN)
                self.assertEqual((status, json.loads(payload)), (400, {"error": "invalid_multipart_part"}))

    @unittest.skipUnless(os.environ.get("RUN_REAL_OCR") == "1", "requires local Tesseract and Swagger distribution")
    def test_installed_swagger_and_real_multipart_ocr(self):
        engine = Tesseract(tessdata=os.environ.get("OCR_TESSDATA"))
        self.start(engine, os.environ.get("OCR_SWAGGER_ASSETS"))
        self.assertEqual(self.call("GET", "/docs")[0], 200)
        status, script, _ = self.call("GET", "/docs/swagger-ui-bundle.js")
        self.assertEqual(status, 200)
        self.assertIn(b"SwaggerUIBundle", script)
        status, result, _ = self.upload([("front", "synthetic.png", "image/png", fixture())])
        self.assertEqual(status, 201)
        evidence = result["sides"]["front"]["recognition"]
        self.assertEqual(evidence["engine"], "tesseract")
        self.assertIn("tesseract", evidence["engineVersion"])
        self.assertIn("SYNTHETIC", evidence["rawText"])
