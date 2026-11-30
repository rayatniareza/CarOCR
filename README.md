# Iranian Vehicle Registration Card OCR

Starter workspace for an OCR product that extracts structured data from the front and back of Iranian vehicle registration / identification cards.

## Project status

**Phase 0 — Discovery and architecture preparation.** No application source code, database migrations, API implementation, or production OCR model is included yet.

The two supplied sample images were inspected to identify visible field labels. They are intentionally **not copied into this starter archive** because they contain personal and vehicle identifiers. Keep original samples in a restricted, access-controlled evaluation dataset outside Git.

## Quick start

1. Extract this archive into a new project directory.
2. Open that directory in OpenCode.
3. Start a new session and select `ocr-lead` (or use the configured default agent).
4. Submit `tasks/001-discovery-and-architecture.md`.
5. Review the discovery report and explicitly approve the proposed baseline before authorizing implementation.

OpenCode discovers project agents in `.opencode/agents/` and skills in `.opencode/skills/`. See `docs/OPENCODE-SETUP.md`.

## Team

- `ocr-lead` — primary orchestrator
- `product-analyst` — product requirements and workflows
- `ocr-specialist` — OCR engines, recognition and extraction
- `computer-vision-engineer` — image quality, card localization and preprocessing
- `solution-architect` — architecture, API and data model
- `qa-security-reviewer` — evaluation, privacy, security and quality gates

## Important design principles

- Never silently guess or fabricate an OCR value.
- Preserve raw OCR output alongside normalized values.
- Every extracted field must carry provenance and confidence.
- Separate recognition confidence from business-rule validation.
- Treat front/back consistency checks as evidence, not proof of authenticity.
- Require human review for uncertain or conflicting high-impact fields.
- Do not treat a QR/barcode payload as trusted until its format and integrity are independently verified.
- Do not log raw card images, national IDs, VINs, or full OCR payloads by default.

## Contents

- `AGENTS.md` — project-wide instructions
- `opencode.json` — OpenCode project configuration
- `.opencode/agents/` — agent team
- `.opencode/skills/` — reusable specialist workflows
- `docs/product/` — scope, field catalog, workflows
- `docs/architecture/` — proposed pipeline, schema, API outline
- `docs/quality/` — evaluation and test strategy
- `docs/security/` — privacy and security baseline
- `docs/research/` — technology evaluation notes
- `docs/decisions/` — architecture decision records
- `tasks/` — initial discovery task and later implementation gate
