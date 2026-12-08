# Reproduce the local texture benchmark

Run from the CarOCR project directory in PowerShell. Use a fresh output folder.
Existing isolated OpenCV and NumPy are reused. The attached examples are
qualitative controls; the file-level experiment uses the existing 15-source
inventory (including the matching-name chip JPEG).

```powershell
$base = 'C:\Users\r.rayatnia\Downloads\CarOcr'
$norm = "$base\normalization-test\results\redesign-20261206"
$results = "$base\template-classification-test\results"
$out = "$results\texture-benchmark-reproduce"
$env:PYTHONPATH = "$norm\experiment-deps"
.\.venv312\Scripts\python.exe -B 'docs\experiments\localized_chip_qr\test_texture.py' -v
.\.venv312\Scripts\python.exe -B 'docs\experiments\localized_chip_qr\run_texture.py' `
  --prior "$results\localized-chip-qr-20261207\localized-results.json" `
  --normalization $norm --input "$base\normalization-test\input" `
  --annotation "$base\annotation-20261206T132517124661Z-f07bccfa.json" `
  --deps "$norm\experiment-deps" --output $out
.\.venv312\Scripts\python.exe -B 'docs\experiments\template_classification\serve_review.py' `
  --root $out --port 8886 --open-browser
```

`texture-results.json` includes every candidate's measurements, texture decisions,
and timing, plus source results and transformed-copy probes. `index.html` displays
crop diagnostics, separation charts and JSON review controls. Method F reuses
already computed supporting signals; its timing excludes detector reruns.
