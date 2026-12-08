"""Loopback-only private rectangle session; no application/OCR integration."""
import argparse
import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import threading
from urllib.parse import urlsplit
import uuid

FIELD_KEYS = ("usage", "system", "type", "model_year", "capacity", "fuel_type", "color",
              "engine_number", "chassis_number", "body_number", "serial_number")


def validate_annotation(value, session):
    expected_keys = {"schemaVersion", "templateId", "templateVersion", "cardSide", "coordinateFrame",
                     "canonicalImage", "normalization", "sourceProvenance", "referenceApproval",
                     "annotationCompletionStatus", "fields"}
    if not isinstance(value, dict) or set(value) != expected_keys:
        raise ValueError("Unexpected annotation properties")
    if (value["schemaVersion"] != "rectangular-card-rois/1" or value["cardSide"] != "back"
            or value["coordinateFrame"] != "normalized_image_pixel_edges"):
        raise ValueError("Unsupported annotation schema")
    for key in ("templateId", "templateVersion", "canonicalImage", "normalization", "sourceProvenance"):
        if value[key] != session[key]:
            raise ValueError("Annotation does not match prepared reference")
    if value["referenceApproval"] not in ("pending_owner_visual_approval", "owner_approved_for_annotation"):
        raise ValueError("Invalid reference approval")
    fields = value["fields"]
    if not isinstance(fields, dict) or set(fields) != set(FIELD_KEYS):
        raise ValueError("Invalid field list")
    for field in fields.values():
        if not isinstance(field, dict) or set(field) - {"status", "rectangle", "readingOrientationDegreesCCW"}:
            raise ValueError("Unexpected field properties; values are not accepted")
        if field.get("status") not in ("defined", "undefined", "not_present"):
            raise ValueError("Invalid field status")
        if type(field.get("readingOrientationDegreesCCW")) is not int or field["readingOrientationDegreesCCW"] not in (0, 90, 180, 270):
            raise ValueError("Invalid field reading orientation")
        if field["status"] == "defined":
            r = field.get("rectangle")
            if not isinstance(r, dict) or set(r) != {"x", "y", "width", "height"}:
                raise ValueError("Invalid rectangle")
            if not all(type(v) is int for v in r.values()):
                raise ValueError("Rectangle coordinates must be integer pixel edges")
            if (r["x"] < 0 or r["y"] < 0 or r["width"] < 1 or r["height"] < 1
                    or r["x"] + r["width"] > session["canonicalImage"]["width"]
                    or r["y"] + r["height"] > session["canonicalImage"]["height"]):
                raise ValueError("Rectangle outside reference")
        elif "rectangle" in field:
            raise ValueError("Absent/undefined field must have no rectangle")
    completion = "complete" if all(f["status"] != "undefined" for f in fields.values()) else "in_progress"
    if value["annotationCompletionStatus"] != completion:
        raise ValueError("Incorrect completion status")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", required=True, type=Path)
    parser.add_argument("--port", type=int, default=8879)
    parser.add_argument("--open-browser", action="store_true")
    args = parser.parse_args()
    root = args.session.resolve()
    manifest = json.loads((root / "session.json").read_text(encoding="utf-8"))
    assert hashlib.sha256((root / "reference.png").read_bytes()).hexdigest() == manifest["canonicalImage"]["sha256"]
    token_file = root / "local-access-token.txt"
    if not token_file.exists():
        with token_file.open("x", encoding="ascii") as file:
            file.write(secrets.token_urlsafe(32))
    token = token_file.read_text(encoding="ascii").strip()
    origin = f"http://127.0.0.1:{args.port}"
    prefix = f"/s/{token}/"
    save_lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # No image identifiers, access tokens or annotation payloads in logs.

        def send_bytes(self, status, content, media):
            self.send_response(status)
            self.send_header("Content-Type", media)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(content)

        def send_json(self, status, value):
            self.send_bytes(status, json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def route(self):
            if self.headers.get("Host") != f"127.0.0.1:{args.port}" or self.headers.get("Sec-Fetch-Site") == "cross-site":
                return None, None
            path = urlsplit(self.path).path
            if not path.startswith(prefix):
                return None, None
            suffix = path[len(prefix):]
            test = suffix.startswith("test/")
            if test:
                suffix = suffix[len("test/"):]
            return root / "browser-test" if test else root, suffix

        def do_GET(self):
            folder, name = self.route()
            if folder is None:
                return self.send_json(404, {"error": "Not found"})
            if name == "session.json":
                session = json.loads((folder / "session.json").read_text(encoding="utf-8"))
                session["saveToken"] = token
                return self.send_json(200, session)
            if name == "saved.json":
                annotations = folder / "annotations"
                files = sorted(p for p in annotations.glob("annotation-*.json")
                               if not p.name.endswith("-template-draft.json")) if annotations.exists() else []
                saved = json.loads(files[-1].read_text(encoding="utf-8")) if files else None
                return self.send_json(200, saved)
            allowed = {"": ("index.html", "text/html; charset=utf-8"),
                       "rectangular-roi.js": ("rectangular-roi.js", "text/javascript; charset=utf-8"),
                       "reference.png": ("reference.png", "image/png"),
                       "browser-checks.js": ("browser-checks.js", "text/javascript; charset=utf-8")}
            if name not in allowed:
                return self.send_json(404, {"error": "Not found"})
            filename, media = allowed[name]
            # Test and owner use identical code; only image and manifest differ.
            file = (root if filename in ("index.html", "rectangular-roi.js", "browser-checks.js") else folder) / filename
            if not file.is_file():
                return self.send_json(404, {"error": "Not found"})
            return self.send_bytes(200, file.read_bytes(), media)

        def do_POST(self):
            folder, name = self.route()
            if (folder is None or name != "save" or self.headers.get("Origin") != origin
                    or not secrets.compare_digest(self.headers.get("X-Annotation-Token", ""), token)):
                return self.send_json(403, {"error": "Local session authorization required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 200000 or self.headers.get("Content-Type") != "application/json":
                    raise ValueError("Invalid request")
                session = json.loads((folder / "session.json").read_text(encoding="utf-8"))
                value = validate_annotation(json.loads(self.rfile.read(length)), session)
                # All saves have unique names; no owner annotations are overwritten.
                from datetime import datetime, timezone
                name = "annotation-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + uuid.uuid4().hex[:8]
                annotations = folder / "annotations"
                with save_lock:
                    annotations.mkdir(exist_ok=True)
                    annotation_path = annotations / (name + ".json")
                    with annotation_path.open("x", encoding="utf-8") as file:
                        json.dump(value, file, ensure_ascii=False, indent=2)
                    reusable = {k: value[k] for k in ("templateId", "templateVersion", "cardSide", "coordinateFrame",
                                                     "fields", "annotationCompletionStatus")}
                    reusable.update(schemaVersion="rectangular-card-template-draft/1",
                                    normalization={k: session["normalization"][k] for k in ("method", "configuration")},
                                    canonicalImage={"width": session["canonicalImage"]["width"],
                                                    "height": session["canonicalImage"]["height"]},
                                    operationallyApproved=False)
                    with (annotations / (name + "-template-draft.json")).open("x", encoding="utf-8") as file:
                        json.dump(reusable, file, ensure_ascii=False, indent=2)
                self.send_json(200, {"filename": annotation_path.name, "annotationPath": str(annotation_path),
                                     "annotation": value})
            except (ValueError, KeyError, TypeError, json.JSONDecodeError):
                self.send_json(400, {"error": "Invalid annotation; nothing saved"})
            except OSError:
                self.send_json(500, {"error": "Local save failed; retry after checking folder access"})

    if args.open_browser:
        # Reopening the exact same live session must not require restarting it.
        from urllib.request import build_opener, ProxyHandler, Request
        import webbrowser
        try:
            opener = build_opener(ProxyHandler({}))
            with opener.open(Request(origin + prefix + "session.json"), timeout=2) as response:
                running = json.load(response)
            if all(running.get(k) == manifest[k] for k in ("templateId", "canonicalImage", "sourceProvenance")):
                webbrowser.open(origin + prefix)
                print("Opened existing private annotation session.", flush=True)
                return
        except (OSError, ValueError):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.daemon_threads = True
    print("Private annotation session ready: " + origin + prefix, flush=True)
    if args.open_browser:
        import webbrowser
        webbrowser.open(origin + prefix)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
