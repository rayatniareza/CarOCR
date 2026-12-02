# Architecture decision proposal

- **Status:** Proposed; no implementation authorization.
- **Date:** 2026-11-29

## Context

Product needs front-only, back-only and paired card processing, traceable candidate values, human review, and privacy controls. Current documents identify no approved stack, provider, hosting, storage, throughput, latency target, or retention policy. Sample-derived layouts are provisional.

## Proposed logical decision

Adopt logical boundaries and an engine-neutral, versioned job/result contract. Keep API/control responsibilities distinct from bounded document-processing stages, even if a low-volume prototype deploys them together. The flow is: intake/authz and limits → isolated file decode → quality and side/card detection → optional traceable rectification → versioned region localization → OCR adapter → parsing/normalization/validation → conditional reconciliation → review/result.

Keep original OCR evidence immutable; keep any reviewer correction separate. Distinguish engine score from calibrated confidence. Separate QR/barcode decoding. Store binary images separately from transactional records. Pin schema, pipeline, template, model and transformation versions to each run.

## Alternatives and trade-offs

- **Inline single service:** lowest operational complexity; inference can block API capacity and has weaker isolation/retry behavior.
- **Durable asynchronous workers:** bounded execution and robust variable-latency/retry handling; adds queue/state/idempotency/operations complexity.
- **Job-resource contract with either execution mode:** preserves client semantics; permits inline processing initially, durable workers if measured needs justify them. Recommended as a contract, not a commitment to asynchronous deployment.
- **Managed OCR:** lower model operations; introduces provider, data-transfer, retention, residency, subprocessor, cost and coupling risks. Requires explicit authorization.
- **Self-hosted OCR:** stronger control of data/versioning; requires model serving, compute sizing, updates and support.

## Consequences and constraints

- No framework, database, queue, cloud, OCR engine, hosting shape or synchronous/asynchronous implementation is selected here.
- Enforce file/pixel/time/memory/concurrency bounds and isolate decoding/inference.
- Make job creation and processing retries idempotent; never duplicate review effects or silently replace completed evidence.
- Use opaque identifiers and redact images/raw identifiers from logs, traces and telemetry by default.
- Require explicit data lifecycle, access-control, encryption and deletion decisions before production.
- Treat unmatched templates as unknown/review, not closest-match success.

## Required decisions before implementation

1. User/domain field semantics, required fields and review ownership.
2. Dataset authority and privacy/legal review.
3. Selected OCR/model based on representative benchmark.
4. Hosting/provider, upload and storage model, retention/deletion.
5. Volume/latency/availability requirements and execution mode.
6. Authentication, tenant isolation, review roles and audit retention.
7. API error, idempotency, webhook and deletion semantics.

## Sources and evidence

Logical proposal based on existing `PROPOSED-PIPELINE.md`, `DATA-CONTRACT.md`, product and privacy documents and specialist discovery findings. OCR support source links are in `docs/discovery/DISCOVERY-REPORT.md`. No cost or performance estimates are available.
