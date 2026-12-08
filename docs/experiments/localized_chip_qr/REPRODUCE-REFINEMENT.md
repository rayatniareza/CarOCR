# Reproduce the chip/QR refinement

Run from the CarOCR project directory in PowerShell. Use a fresh private output
directory. These commands reuse existing data and the earlier isolated OpenCV
and NumPy installation.

```powershell
$base = 'C:\Users\r.rayatnia\Downloads\CarOcr'
$norm = "$base\normalization-test\results\redesign-20261206"
$results = "$base\template-classification-test\results"
$out = "$results\chip-qr-refinement-reproduce"
$annotation = "$base\annotation-20261206T132517124661Z-f07bccfa.json"
$env:PYTHONPATH = "$norm\experiment-deps"
.\.venv312\Scripts\python.exe -B 'docs\experiments\localized_chip_qr\test_refinement.py' -v
.\.venv312\Scripts\python.exe -B 'docs\experiments\localized_chip_qr\test_detectors.py' --deps "$norm\experiment-deps" -v
.\.venv312\Scripts\python.exe -B 'docs\experiments\localized_chip_qr\run_refinement.py' `
  --prior "$results\localized-chip-qr-20261207" --normalization $norm `
  --input "$base\normalization-test\input" --annotation $annotation `
  --deps "$norm\experiment-deps" --output $out
.\.venv312\Scripts\python.exe -B 'docs\experiments\localized_chip_qr\verify_refinement.py' `
  --prior "$results\localized-chip-qr-20261207" --output $out
.\.venv312\Scripts\python.exe -B 'docs\experiments\template_classification\serve_review.py' `
  --root $out --port 8884 --open-browser
```

In the delivered run, `refinement-results.json` reports source decisions, the
unfrozen experimental decisions, per-candidate evidence, timings and source
gains/losses versus the original detector representation. `sample-*/results.json`
records geometry and diagnostics. HSV/LAB masks, QR overlays and enhanced crops
are private, under the displayed candidate folders. `failure-analysis-and-protocol.md`
contains the pre-run case review.

Owner corrections and recognizability are separate inputs. Export downloads
`owner-chip-qr-refinement-review.json`; use the private results folder as its
destination. Owner selections are kept in the current page until exported.
No experiment output is admitted to the operational pipeline.
