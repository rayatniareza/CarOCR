# Task 002 implementation backlog

| Milestone | Work and dependencies | Acceptance |
|---|---|---|
| M1 | Versioned synthetic local benchmark; no new real-image collection | Report versions, denominators and fixture results, not real-card accuracy |
| M2 | Isolated JPEG/PNG decode and conservative preprocessing | Reject invalid input; trace orientation and quality; abstain on unknown geometry |
| M3 | Local replaceable OCR and conservative extraction; follows M2 | Preserve machine evidence, independent VIN/chassis, nullable calibration and unavailable states |
| M4 | Authenticated upload, immutable results and append-only review; follows M2–M3 | End-to-end upload to stored OCR; reject unauthorized and stale edits |
| M5 | Local operations, reliability and release gates | Test deletion and security controls; require representative benchmark and security sign-off before production |

First slice spans M2–M4. No starter images are present; use generated fixtures.

## Resume checkpoint

- The project directory is writable at the OS level, but OpenCode still returned `Permission denied: edit` for `vehicle_ocr/__init__.py` and did not create it. `.opencode/agents/ocr-lead.md` denies edits by default and only allows `docs/**` and `tasks/**`. Application files were not written through another tool.
- The baseline explicitly requires authorization for every object/action and an authenticated review actor (sections 4 and 6). The first slice should use the smallest access control that meets those requirements, not add an account-management or external identity service.
- The local virtual environment has Pillow 12.3.0. Tesseract is not on `PATH`; the earlier Homebrew output identifies 5.5.5 as the candidate formula but does not establish a working installation or available language packs.
- No application or tests ran. Next: enable source and test edits in the active agent, verify the actual Tesseract version and `fas`/`eng` availability, then implement and run the synthetic end-to-end slice.

## Swagger verification — first execution

- `pwd` confirmed the project directory and shell execution works. The active
  agent specifies `shell: ask`; no separate approval prompt was visible to the
  assistant during read-only checks.
- `.venv` imports Pillow 12.3.0. Tesseract was not found on `PATH` or at common
  package-manager paths, so `fas` and `eng` could not be verified. The local
  `swagger-ui-dist` dependency was absent. No installation attempted pending
  approval.
- `.venv/bin/python -B -m unittest discover -s tests -v`: 9 tests in 8.652 s;
  7 passed, 2 opt-in tests skipped. Passing tests exercised loopback HTTP with
  stub recognition, synthetic PNG/JPEG uploads, auth, schema and docs routes
  with asset fixtures, field/status shape, SQLite retrieval and deletion.
- The real OCR tests, installed Swagger UI and live port 8765 remain pending.
