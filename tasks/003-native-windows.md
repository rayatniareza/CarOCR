# Native Windows compatibility

## Scope and acceptance

Authorized by the user to adapt the local prototype for native Windows, without
WSL. Preserve the existing POSIX implementation, API contract, private result
storage, image-worker resource limits and subprocess time/output budgets.
Acceptance: Windows binary pipe I/O, timeout and overflow tests; private SQLite
creation/reopen/delete and rejection of shared ACLs; bounded image workers;
existing synthetic JSON/multipart HTTP regressions.

## Changes

- `vehicle_ocr/child.py`: Windows threaded pipe I/O with bounded buffers and a
  shared deadline; minimal Windows-compatible subprocess environment. POSIX
  selector implementation retained.
- `vehicle_ocr/windows.py`: stdlib Windows API bindings for private current-user
  and SYSTEM ACLs, reparse-point rejection, and image-worker Job Object limits.
- `vehicle_ocr/store.py`: platform-specific storage privacy checks. Existing
  permissive Windows directories/databases are rejected, not silently modified.
- `vehicle_ocr/imaging.py`: Windows CPU/memory limits instead of Unix `resource`.
- `vehicle_ocr/ocr.py`: Windows runtime environment and CRLF TSV support while
  preserving the original OCR output.
- `tests/test_portability.py`, `tests/test_slice.py`: portability regressions and
  platform-independent private result-directory fixture.
- `vehicle_ocr/README.md`, `README.md`: native PowerShell setup and corrected
  application status.

## Verification on Windows / Python 3.12.10

- Initial `.venv312\Scripts\python.exe -B -m unittest discover -s tests -v`
  failed to import both existing test modules because Pillow was missing.
- With explicit user permission,
  `.venv312\Scripts\python.exe -m pip install -r vehicle_ocr/requirements.txt`
  successfully installed the existing pinned Pillow 12.3.0 dependency.
- `.venv312\Scripts\python.exe -B -m unittest -v tests.test_portability`:
  13 tests, 12 passed, 1 POSIX-only test skipped.
- Final `.venv312\Scripts\python.exe -B -m unittest discover -s tests -v`:
  23 tests in 3.704 seconds, 20 passed, 3 skipped (POSIX permissions and two
  opt-in real-Tesseract tests).
- `git diff --check`: exit 0; only a Git LF/CRLF conversion warning for README.

## Remaining limitations

Tesseract was not found on PATH. No Tesseract installer or language models were
installed, no real OCR was executed, and installed Swagger assets were not
verified. Swagger HTTP routes were tested using local synthetic asset fixtures.
POSIX behavior was retained but not executed on this Windows machine.
Use synthetic data and loopback only; this remains a non-production prototype.
Unrelated pre-existing working-tree changes were left untouched.
