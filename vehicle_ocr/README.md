# Local OCR vertical slice

Run from the repository root on macOS or Linux with Python 3.11+ and local
Tesseract 5 with the `fas` and `eng` traineddata files:

```sh
.venv/bin/python -m pip install -r vehicle_ocr/requirements.txt
tesseract --version
tesseract --list-langs
.venv/bin/python -m unittest discover -s tests -v
RUN_REAL_OCR=1 .venv/bin/python -m unittest -v tests.test_slice
export OCR_API_TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(32))')"
.venv/bin/python -m vehicle_ocr.api --data-dir /path/to/private-result-directory
```

Create the parent of the result directory first. Use a location outside Git;
the directory must be private and must not be a symlink. Use `--tessdata` for
the service or `OCR_TESSDATA` for the real-engine test if model discovery fails.

The service listens on `127.0.0.1:8765` by default. Supply
`Authorization: Bearer <token>` in the header for all operations.

## Swagger UI

Provision the local, pinned Swagger distribution with `npm install --prefix
vehicle_ocr --ignore-scripts`. The service also accepts `--swagger-assets`
pointing to a trusted `swagger-ui-dist` directory. There is no CDN fallback;
`/docs` reports `swagger_assets_unavailable` if the bundle is missing.

Open **http://127.0.0.1:8765/docs**, choose **Authorize**, and paste the token
value without the `Bearer` prefix. Authorization is not saved across reloads.
Expand **POST /v1/vehicle-cards**, choose **Try it out** and
`multipart/form-data`, then select a JPEG or PNG for `front`, `back`, or both.
Leave the unused side empty. Click **Execute** and inspect the response body
and the individual side statuses. Use the same document ID in the GET or
DELETE operation. The OpenAPI document is at `/openapi.json`.

- `POST /v1/vehicle-cards`: send named `front` and/or `back` JPEG/PNG file
  parts as `multipart/form-data`. The existing `application/json` transport
  also accepts `front` and/or `back` objects containing `contentType` and
  base64 `data`. Both use the same pipeline and return `201` and the saved
  result. Each decoded upload is limited to 5 MiB and 12 million pixels.
- `GET /v1/vehicle-cards/{documentId}` returns the stored result.
- `DELETE /v1/vehicle-cards/{documentId}` deletes the stored result.
- Errors use `{"error":"code"}`. Sensitive responses are marked `no-store`.

Images are not stored; the local SQLite database stores OCR snapshots until
explicit deletion. Logical deletion does not guarantee removal from disk
history or backups. Use only synthetic data until the production privacy and
security gates are met. Do not expose this single-principal server to a network.

The slice retains native Tesseract TSV, reconstructed text, token geometry,
raw scores and versions. It reports structured field states without assigning
values from an unverified layout. Calibrated confidence is unavailable, and
VIN/chassis are distinct. Field extraction and human review remain follow-on
work. The test suite includes a generated synthetic fixture and an opt-in
test that exercises real Tesseract through HTTP; neither establishes
field-level accuracy on actual vehicle cards.
