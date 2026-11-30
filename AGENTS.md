# Project Instructions — Vehicle Card OCR

## Mission
Build a reliable document-understanding service for Iranian vehicle registration/identification cards, handling both front and back images and returning structured, reviewable data.

## Current phase and authorization
The repository starts in discovery/planning mode. For Task 001:
- Read this file, `README.md`, all relevant files under `docs/`, and applicable Skills.
- Delegate specialist work to the named subagents.
- Research current public documentation and cite primary sources.
- Create or update documentation only under `docs/` and `tasks/`.
- Do not create application source code, install dependencies, create migrations, deploy services, or modify runtime configuration.
- Do not overwrite existing documents without reading them first.
- If a file-writing operation fails repeatedly, stop and ask the user to create the file manually; provide the exact path and complete content. Do not retry the same invalid operation indefinitely.
- Present a consolidated discovery report and wait for explicit user approval.

## Product invariants
1. Support front-only, back-only, and paired front+back submissions, while marking missing-side data as unavailable.
2. Keep original OCR text, normalized value, confidence, field location, source side, and validation results.
3. Never convert uncertainty into a confident value.
4. Do not infer personal data that is not visibly present.
5. Preserve original script and a canonical representation where normalization is safe.
6. Treat OCR as assistive extraction, not legal verification or vehicle ownership verification.
7. Keep QR/barcode decoding separate from OCR and record its provenance.
8. Human review is a first-class workflow, not an exception hidden in logs.

## Engineering rules
- Prefer small, testable components and explicit interfaces.
- Keep OCR engine adapters replaceable.
- Keep image preprocessing deterministic and traceable.
- Use typed contracts and versioned API responses.
- Separate field-level validation from whole-document quality scoring.
- Never store secrets in source control.
- Do not add a technology solely because it is fashionable; justify operational cost and complexity.
- Document assumptions, alternatives, trade-offs, and open questions.

## Data handling
Vehicle cards can contain personal identifiers and sensitive vehicle identifiers.
- Use synthetic or irreversibly redacted fixtures in the repository.
- Store original samples only in a restricted dataset location approved by the user.
- Do not send sample images to third-party services without explicit authorization.
- Redact identifiers in logs, screenshots, reports, and issue descriptions.
- Define retention, deletion, access control, and encryption before production use.

## Verification
Any implementation task must define acceptance criteria and tests before coding. Report commands run and their actual outcomes. Never claim tests passed unless they were executed successfully.
