# Task 001 — Discovery, OCR feasibility and architecture proposal

## Objective
Produce an evidence-based product and technical baseline for an OCR service that extracts structured information from the front and back of Iranian vehicle registration/identification cards.

## Mandatory preparation
1. Read `AGENTS.md`, `README.md`, all documents under `docs/`, and relevant `.opencode/skills/`.
2. Inspect the current repository state. Do not assume it is empty.
3. Delegate specialist analysis to all five named subagents.
4. Use current official documentation for OCR engine/model claims. Cite sources with URLs and access date.

## Workstreams
### A. Product analysis — product-analyst
- Validate actors, use cases, workflows and MVP boundaries.
- Review `docs/product/FIELD-CATALOG.md`.
- Identify ambiguities in labels and field semantics.

### B. OCR feasibility — ocr-specialist
- Compare Persian/English OCR candidates and version-specific language support.
- Propose field-aware recognition and normalization.
- Define confidence and abstention design.
- Recommend a benchmark, not an unsupported accuracy promise.

### C. Computer vision — computer-vision-engineer
- Propose capture-quality checks, card/side detection, rectification, region localization and optional QR/barcode handling.
- Address layout drift and template versioning.

### D. Architecture — solution-architect
- Propose component architecture, deployment shape, API outline, data model and operational behavior.
- Compare alternatives and document trade-offs.

### E. QA/security — qa-security-reviewer
- Define dataset/annotation/evaluation methodology and release gates.
- Review privacy, upload security, retention, access control and third-party processing risks.

## Deliverables
Create or update documentation only:
1. `docs/discovery/DISCOVERY-REPORT.md`
2. `docs/product/REQUIREMENTS.md`
3. `docs/product/OPEN-QUESTIONS.md`
4. `docs/architecture/ARCHITECTURE-DECISION.md`
5. `docs/architecture/API-CONTRACT.md`
6. `docs/quality/ACCEPTANCE-CRITERIA.md`
7. `docs/security/THREAT-MODEL.md`
8. `docs/decisions/` ADRs for decisions that have enough evidence

The discovery report must contain:
- executive summary and recommended MVP
- observed sample facts vs assumptions vs externally verified facts
- field catalog review and unresolved field semantics
- OCR engine comparison with official source links and version-specific Persian support
- image-processing and extraction pipeline
- user journeys, including low-confidence human review
- architecture options and recommendation
- conceptual data model and API contract
- evaluation dataset and metrics
- privacy/security risks and mitigations
- cost/latency/operational trade-offs where evidence is available
- prioritized open questions
- phased roadmap
- explicit approval checklist

## Constraints
- No application code, dependency installation, database migration, API implementation, deployment or production data processing.
- Do not modify images or copy original personal identifiers into reports.
- Use redacted examples only.
- Do not invent official card standards or legal requirements.
- Do not claim that QR/barcode payloads are authentic or authoritative.
- Do not claim accuracy without benchmark evidence.
- If writing fails repeatedly, stop and ask the user to create the file manually; give exact path and full content.
- Do not overwrite an existing file without reading it first.

## Completion protocol
Return a concise summary and list every created/updated file. Identify unverified items, disagreements, assumptions and blockers. Present approval decisions separately. Stop and wait for explicit user approval before implementation.
