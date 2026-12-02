"""Loopback single-principal HTTP API; one request at a time."""
import argparse
import base64
import binascii
from email import policy
from email.errors import UndecodableBytesDefect
from email.parser import BytesParser
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import re
import socket
import sqlite3
import sys
import time

from .errors import ServiceError
from .imaging import MAX_IMAGE
from .ocr import Tesseract
from .pipeline import process
from .store import Store
from .templates import TemplateRegistry
from .swagger import API_PATH as ROOT, ASSETS, HTML, INIT, OPENAPI_BYTES, find_assets

DOCUMENT = re.compile(ROOT + r"/([a-f0-9]{32})")
MAX_BODY = 2 * (4 * ((MAX_IMAGE + 2) // 3)) + 1024
MAX_MULTIPART_BODY = 2 * MAX_IMAGE + 16384


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def multipart_images(content_type, body):
    # Reject folded/injected HTTP headers and nonstandard transfer encodings.
    if len(content_type) > 256 or any(not 32 <= ord(c) < 127 for c in content_type):
        raise ServiceError("invalid_multipart", 400)
    try:
        message = BytesParser(policy=policy.default).parsebytes(
            b"Content-Type: " + content_type.encode("ascii") + b"\r\n\r\n" + body)
        boundary = message.get_boundary()
        if (not message.is_multipart() or message.defects or not boundary or len(boundary) > 70
                or getattr(message["Content-Type"], "defects", ())):
            raise ServiceError("invalid_multipart", 400)
        images, seen = {}, set()
        for part in message.iter_parts():
            dispositions = part.get_all("Content-Disposition", [])
            types = part.get_all("Content-Type", [])
            if (part.defects or part.is_multipart() or len(dispositions) != 1 or len(types) > 1
                    or any(not isinstance(defect, UndecodableBytesDefect)
                           for header in dispositions for defect in getattr(header, "defects", ()))
                    or any(getattr(header, "defects", ()) for header in types)
                    or part.get_content_disposition() != "form-data"
                    or part.get("Content-Transfer-Encoding") is not None):
                raise ServiceError("invalid_multipart_part", 400)
            # Browsers send UTF-8 filenames, which the email parser flags as
            # non-ASCII MIME tokens. Accept valid UTF-8, not malformed bytes or
            # other header defects. Filenames are never used as storage paths.
            for name, value in part.raw_items():
                if name.lower() == "content-disposition":
                    try:
                        value.encode("ascii", "surrogateescape").decode("utf-8")
                    except UnicodeError:
                        raise ServiceError("invalid_multipart_part", 400) from None
            side = part.get_param("name", header="Content-Disposition")
            if side not in {"front", "back"} or side in seen:
                raise ServiceError("invalid_or_duplicate_side", 400)
            seen.add(side)
            data = part.get_payload(decode=True)
            filename = part.get_filename()
            if not data and not filename:
                continue  # Browser representation of an unselected file input.
            if not filename or not data:
                raise ServiceError("empty_or_missing_image_file", 400)
            if len(data) > MAX_IMAGE:
                raise ServiceError("image_too_large", 413)
            media = part.get_content_type() if types else "application/octet-stream"
            if media == "application/octet-stream":
                if data.startswith(b"\x89PNG\r\n\x1a\n"):
                    media = "image/png"
                elif data.startswith(b"\xff\xd8\xff"):
                    media = "image/jpeg"
            images[side] = data, media
        if not images:
            raise ServiceError("no_image_selected", 400)
        return images
    except (ValueError, TypeError, RecursionError):
        raise ServiceError("invalid_multipart", 400) from None


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def log_message(self, *args):
        pass

    def send_error(self, code, message=None, explain=None):
        self._reply(code, {"error": "invalid_http_request"})

    def _reply(self, status, payload):
        data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self._send(status, "application/json", data)

    def _send(self, status, content_type, data):
        self.close_connection = True
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(data)

    def _check_origin(self):
        hosts = self.headers.get_all("Host", [])
        expected = f"127.0.0.1:{self.server.server_port}"
        origins = self.headers.get_all("Origin", [])
        if hosts != [expected] or origins not in ([], [f"http://{expected}"]):
            raise ServiceError("invalid_request_origin", 403)

    def _authorize(self):
        self._check_origin()
        headers = self.headers.get_all("Authorization", [])
        supplied = headers[0].encode("utf-8") if len(headers) == 1 else b""
        if not hmac.compare_digest(supplied, self.server.credential):
            raise ServiceError("unauthorized", 401)

    def _images(self):
        if self.headers.get("Transfer-Encoding") is not None or self.headers.get("Content-Encoding") is not None:
            raise ServiceError("unsupported_encoding", 400)
        types = self.headers.get_all("Content-Type", [])
        if len(types) != 1:
            raise ServiceError("unsupported_content_type", 415)
        media = types[0].split(";", 1)[0].strip().lower()
        if media not in {"application/json", "multipart/form-data"}:
            raise ServiceError("unsupported_content_type", 415)
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,9}", lengths[0]):
            raise ServiceError("invalid_content_length", 400)
        remaining = int(lengths[0])
        if remaining > (MAX_MULTIPART_BODY if media == "multipart/form-data" else MAX_BODY):
            raise ServiceError("request_too_large", 413)
        body = bytearray()
        deadline = time.monotonic() + 10
        while remaining:
            seconds = deadline - time.monotonic()
            if seconds <= 0:
                raise ServiceError("request_timeout", 408)
            self.request.settimeout(min(seconds, 5))
            part = self.rfile.read1(min(remaining, 65536))
            if not part:
                raise ServiceError("incomplete_request", 400)
            remaining -= len(part)
            body.extend(part)
        if media == "multipart/form-data":
            return multipart_images(types[0], bytes(body))
        try:
            obj = json.loads(body.decode("utf-8"), object_pairs_hook=unique_pairs)
            if not isinstance(obj, dict) or not obj or set(obj) - {"front", "back"}:
                raise ValueError("invalid sides")
            images = {}
            for side, item in obj.items():
                if not isinstance(item, dict) or set(item) != {"contentType", "data"}:
                    raise ValueError("invalid image shape")
                if not all(isinstance(x, str) for x in item.values()):
                    raise ValueError("invalid image values")
                if len(item["data"]) > 4 * ((MAX_IMAGE + 2) // 3):
                    raise ServiceError("image_too_large", 413)
                images[side] = base64.b64decode(item["data"], validate=True), item["contentType"]
            return images
        except (ValueError, UnicodeError, binascii.Error, RecursionError):
            raise ServiceError("invalid_submission", 400) from None

    def _dispatch(self):
        self._authorize()
        if self.command == "POST" and self.path == ROOT:
            result = process(self._images(), self.server.recognizer, self.server.templates)
            return 201, self.server.store.save(result)
        match = DOCUMENT.fullmatch(self.path)
        if match and self.command in {"GET", "DELETE"}:
            document_id = match[1]
            if self.command == "GET":
                result = self.server.store.get(document_id)
                if result is not None:
                    return 200, result
            elif self.server.store.delete(document_id):
                return 200, {"deleted": True}
        raise ServiceError("not_found", 404)

    def _handle(self):
        try:
            if self.command == "GET" and self.path in {
                "/docs", "/docs/", "/docs/init.js", "/openapi.json", *ASSETS
            }:
                self._check_origin()
                self._serve_documentation()
                return
            status, payload = self._dispatch()
        except ServiceError as exc:
            status, payload = exc.status, {"error": exc.code}
        except socket.timeout:
            status, payload = 408, {"error": "request_timeout"}
        except sqlite3.Error:
            status, payload = 503, {"error": "storage_unavailable"}
        except Exception:
            status, payload = 500, {"error": "internal_error"}
        try:
            self.request.settimeout(5)
            self._reply(status, payload)
        except OSError:
            pass

    do_POST = do_GET = do_DELETE = _handle

    def _serve_documentation(self):
        if self.path == "/openapi.json":
            media, data = "application/json", OPENAPI_BYTES
        elif self.server.swagger_assets is None:
            raise ServiceError("swagger_assets_unavailable", 503)
        elif self.path in {"/docs", "/docs/"}:
            media, data = "text/html; charset=utf-8", HTML
        elif self.path == "/docs/init.js":
            media, data = "text/javascript; charset=utf-8", INIT
        else:
            filename, media = ASSETS[self.path]
            try:
                data = (self.server.swagger_assets / filename).read_bytes()
            except OSError:
                raise ServiceError("swagger_assets_unavailable", 503) from None
        try:
            self._send(200, media, data)
        except OSError:
            pass


class Server(HTTPServer):
    request_queue_size = 4

    def __init__(self, port, token, store, recognizer, swagger_assets=None, templates=None):
        if not token or not re.fullmatch(r"[A-Za-z0-9_-]{32,256}", token):
            raise ValueError("OCR_API_TOKEN must contain 32–256 URL-safe characters")
        self.credential = f"Bearer {token}".encode("ascii")
        self.store = store
        self.recognizer = recognizer
        self.templates = templates or TemplateRegistry()
        self.swagger_assets = find_assets(swagger_assets)
        super().__init__(("127.0.0.1", port), Handler)

    def handle_error(self, request, client_address):
        pass  # Do not log request contents or tracebacks.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--data-dir", required=True, help="Private local directory outside source control")
    parser.add_argument("--tessdata")
    parser.add_argument("--tesseract", help="Trusted local executable; overrides TESSERACT_CMD / PATH")
    parser.add_argument("--templates", help="Trusted local versioned template-registry JSON (default: no real layouts)")
    parser.add_argument("--swagger-assets", help="Local swagger-ui-dist directory (no CDN)")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        with Server(args.port, os.environ.get("OCR_API_TOKEN"), Store(args.data_dir),
                    Tesseract(executable=args.tesseract, tessdata=args.tessdata), args.swagger_assets,
                    TemplateRegistry(args.templates)) as server:
            print(f"Listening on 127.0.0.1:{server.server_port}", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except ServiceError as exc:
        print(exc.code, file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError, re.error, sqlite3.Error):
        print("local_configuration_error", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
