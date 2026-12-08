# Local OCR vertical slice

Structured extraction is now available for opt-in **synthetic test layouts**.
The recognition-hardening configuration is
`--templates vehicle_ocr/templates/synthetic-v2.json`; the original v1 registry,
fixtures and measurements are preserved. See
[recognition optimization and reliability](../docs/quality/FIELD-RECOGNITION-V2.md)
for frozen development/holdout datasets, regression results and reproduction.
See [Validated Field Extraction](../docs/quality/VALIDATED-FIELD-EXTRACTION.md)
for template registration, rendered fixtures, actual-OCR integration tests,
before/after evaluation and acceptance/review semantics. No real Iranian card
template is shipped or assumed.

Automatic image normalization is available as a separate reusable stage:
[`AUTOMATIC-NORMALIZATION.md`](../docs/quality/AUTOMATIC-NORMALIZATION.md).
Run `python -B -m vehicle_ocr.image_normalization --image <approved-image>
--output <fresh-private-directory>`. The annotation tool now defaults to
normalized-PNG ROI-only mode, without manual geometry. The two approved real
references currently fail boundary checks: no normalized real rear reference
has been produced. The frozen API pipeline is not silently switched to this
unapproved real workflow.
See the [tight-crop investigation](../docs/quality/TIGHT-CROP-INVESTIGATION.md)
for zero-side-margin outline support and private real boundary diagnostics;
absence of background alone is no longer the universal rejection rule.

Run from the repository root with Python 3.11+ and local Tesseract 5 with the
`fas` and `eng` traineddata files. Windows, macOS and Linux are supported.

## Windows (PowerShell, no WSL required)

1. Install Tesseract 5 for Windows using the installer linked by the
   [Tesseract installation documentation](https://tesseract-ocr.github.io/tessdoc/Installation.html).
   Include Persian (`fas`) and English (`eng`) language data. Install Node.js/npm
   as well if you want the Swagger UI.
2. In PowerShell, from the repository root:

```powershell
# Skip creating the environment if .venv312 already exists.
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install -r vehicle_ocr/requirements.txt

# Set the actual installed executable; changing PATH is not required.
$env:TESSERACT_CMD = "C:\Program Files\Tesseract-OCR\tesseract.exe"
Test-Path $env:TESSERACT_CMD
& $env:TESSERACT_CMD --version
& $env:TESSERACT_CMD --list-langs

# .cmd avoids PowerShell's npm.ps1 execution-policy restriction.
npm.cmd install --prefix vehicle_ocr --ignore-scripts

$env:OCR_API_TOKEN = & .\.venv312\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
$env:OCR_API_TOKEN
.\.venv312\Scripts\python.exe -m vehicle_ocr.api --data-dir "$env:LOCALAPPDATA\CarOCR-results"
```

The service creates the results directory with a private Windows ACL granting
access only to the current user and SYSTEM; SQLite files inherit it. Use a new
directory on a local filesystem supporting Windows ACLs (normally NTFS), outside
Git. An existing directory or database granting other principals access is
rejected rather than silently changing its permissions. Symlinks and junctions
at the result-directory/database paths are rejected. Do not manually create the
results directory with default inherited permissions first.

Open **http://127.0.0.1:8765/docs** and authorize using the token printed above.
If model discovery fails, append `--tessdata "C:\Program Files\Tesseract-OCR\tessdata"`
to the server command. If startup prints `ocr_unavailable`, check the Tesseract
executable path and confirm `--list-langs` includes **both** `fas` and `eng`.

Run the regression tests without Tesseract:

```powershell
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -v
```

To include real OCR and installed Swagger assets, after installing both:

```powershell
$env:RUN_REAL_OCR = "1"
.\.venv312\Scripts\python.exe -B -m unittest discover -s tests -v
Remove-Item Env:RUN_REAL_OCR
```

Windows image workers use Job Objects for an 8-second CPU budget and 512 MiB
committed-memory limit. The parent also enforces the existing wall-clock timeout,
input/pixel limits and streamed output budgets. Failure to apply worker limits
fails the request; it does not fall back to an unbounded image decoder.

## macOS / Linux

```sh
python3 -m venv .venv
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
raw scores and versions. Unknown templates produce no accepted business values.
Pass `--templates vehicle_ocr/templates/synthetic-v1.json` only for synthetic
fixtures. `fields` contains evidence-backed candidates and checks; use
`acceptedFields`/`acceptedValue`, not `normalizedCandidate`, as the accepted view.
Critical identifiers always require review; current auto-acceptance is confined
to three low-impact synthetic fields. Calibrated confidence is unavailable,
VIN/chassis remain independent, and a human review-event API is not implemented.
