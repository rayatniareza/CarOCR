# Privacy and Security Baseline

## Data classification
Card images and extracted owner names, national identifiers, plate numbers, VINs, engine/chassis/serial numbers are sensitive operational data. Confirm applicable legal classification and obligations with qualified counsel for target jurisdictions.

## Minimum controls
- Keep original sample images outside Git and public issue trackers.
- Use synthetic or irreversibly redacted fixtures in tests and documentation.
- Encrypt transport and stored objects.
- Enforce authentication, authorization and tenant isolation where applicable.
- Apply least privilege to reviewers and operators.
- Redact identifiers and image payloads from logs, traces, analytics and crash reports.
- Set explicit retention and deletion periods, including backups and temporary files.
- Audit access to images and human corrections.
- Obtain explicit approval before using external OCR/AI APIs; inspect provider retention, training, residency and subprocessors.
- Restrict upload size, dimensions, formats, decompression ratio and processing time.
- Decode untrusted images in isolated, resource-limited workers.
- Do not fetch user-supplied remote URLs unless a controlled SSRF-safe design is approved.

## Abuse and threat scenarios
- MIME/content-type spoofing and parser exploits
- Decompression bombs and oversized images
- Unauthorized document enumeration or access
- Cross-tenant data leakage
- Sensitive values in logs or model prompts
- Temporary-file leakage
- OCR/QR payload prompt or parser injection
- Repeated submissions used for resource exhaustion
- Malicious or misleading QR/barcode content

## Human review
Corrections must be authenticated, authorized, timestamped and auditable. Keep original OCR candidate and corrected value separately. A reviewer correction must not rewrite source evidence.

## Questions for approval
- Which country/jurisdiction governs processing?
- Are images processed locally or sent to a cloud provider?
- Who is the data controller/processor?
- What retention period is required?
- Is customer consent/notice required for the intended deployment?
