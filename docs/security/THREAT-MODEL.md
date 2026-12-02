# Initial threat model — discovery proposal

**Status:** Preliminary; requires architecture, security, privacy and legal-owner review. No implementation authorization.

## Assets and trust boundaries

Sensitive assets: original front/back images, derived crops, raw OCR, normalized identifiers, review corrections, annotations and audit records. Trust boundaries include client → API, API → object storage/database, image decoder/vision/OCR workers, external provider (if authorized), reviewer interface, and optional QR/barcode parser.

## Threats and proposed controls

| Threat | Proposed control |
|---|---|
| Spoofed MIME/file extension, malformed image/parser exploit | Allowlist needed formats; inspect signature and decode; patched libraries; isolated resource-limited worker |
| Oversized file, decompression bomb, CPU/memory/time exhaustion | Bound bytes, dimensions/pixels, decompression, time, memory, concurrency, retries and queues; fail safely |
| Repeated uploads/resource abuse | Authenticated quotas, rate limiting, bounded queues and cost controls |
| Unauthorized document enumeration/access or cross-tenant leak | Object-level authorization, opaque IDs, tenant scoping, least privilege, private storage and access auditing |
| Temporary-file or derived-image leakage | Private isolated temp storage, restrictive permissions, cleanup on success/failure, retention/deletion verification |
| Sensitive values in logs/traces/prompts/crash reports | Default redaction; never log image payloads/raw identifiers; inspect telemetry paths |
| External provider retention/training/residency/subprocessor exposure | No third-party image processing without explicit approval and terms/security review |
| SSRF via remote URL input | Do not fetch user-provided URLs unless explicitly required and separately reviewed with egress/DNS/IP/redirect controls |
| Malicious/misleading QR or barcode payload | Separate adapter and provenance; payload bounds; treat as untrusted data, never instructions or authoritative facts |
| Reviewer misuse or repudiation | Authenticated role-based access, least privilege, attributed/timestamped immutable correction events, audit access |
| Retention beyond purpose or incomplete deletion | Define lifecycle for originals, derivatives, outputs, annotations, logs and backups; verify deletion including temporary data |

## Required decisions and residual risks

Jurisdiction, legal basis/notice/consent, controller/processor roles, cross-border transfer, data-subject processes, retention timelines, provider permissions and dataset/model-training rights remain unresolved. Consult qualified counsel; this document makes no legal determination. Encryption in transit/at rest, key management, incident response and backup expiry need concrete design before production. Resource isolation reduces but does not eliminate parser/model vulnerabilities.

## Source

OWASP, File Upload Cheat Sheet, accessed 2026-11-29: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
