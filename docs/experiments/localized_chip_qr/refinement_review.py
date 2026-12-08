"""Local owner review for refinement; no private data in reusable code."""
import html
import json
from pathlib import Path
import shutil


def render(root, report):
    escape = lambda value: html.escape(str(value), quote=True)
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; img-src 'self'; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>Chip / QR refinement — owner review</title>
<style>
body{font:16px system-ui;margin:1.25rem;background:#edf2f7;color:#152f46}article{background:white;border-radius:10px;padding:1rem;margin:1rem 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.75rem}
figure{margin:0}img{width:100%;height:230px;object-fit:contain;background:#e1e8ed}
figcaption{font-size:.85rem}button,select{font:inherit;padding:.45rem;margin:.3rem}
.controls{background:#edf4fc;padding:.6rem}summary{cursor:pointer;padding:.5rem}nav{display:flex;gap:1rem;flex-wrap:wrap}
pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:430px;overflow:auto}h1,h2{margin-bottom:.4rem}
table{border-collapse:collapse;background:white}td,th{border:1px solid #acbac8;text-align:left;padding:.45rem}
</style>
<h1>Chip / QR refinement — owner review</h1>
<p>Fixed 410×340 search crop. Color and contrast variants are diagnostic. Family proposals are not printed-layout decisions.</p>
<nav><a href="#uncertain">Previously uncertain</a><a href="#regression">Owner-confirmed regression</a><a href="#failure">Normalization failure</a><a href="#methods">Method comparison</a></nav>
<button id="export">Export owner review JSON</button><output id="count">0 reviewed</output>''']
    totals = report["summary"]
    parts.append(f'<p>New family proposals: {len(totals["newlyClassified"])} · confirmed preserved: {totals["confirmedPreserved"]} · '
                 f'experimental changes intercepted by the regression freeze: {len(totals["experimentalWouldChange"])}.</p>')

    def figure(prefix, name, caption):
        url = f"{prefix}/{name}.png"
        return f'<figure><a href="{url}"><img loading="lazy" src="{url}" alt="{escape(caption)}"></a><figcaption>{escape(caption)}</figcaption></figure>'

    for section, title, selected in (
        ("uncertain", "Previously uncertain — review these first", lambda r: bool(r["failureAnalysis"])),
        ("regression", "Owner-confirmed regression sources", lambda r: r["proposal"]["ownerRegressionPinned"]),
        ("failure", "Normalization failure", lambda r: r["previous"] == "Normalization failed"),
    ):
        parts.append(f'<h2 id="{section}">{title}</h2>')
        for row in filter(selected, report["sources"]):
            proposal = row["proposal"]
            parts.append(f'<article data-source="{escape(row["sample"])}"><h3>{escape(row["sample"])}</h3>'
                         f'<p>Previous: <strong>{escape(row["previous"])}</strong> · Proposed: <strong>{escape(proposal["decision"])}</strong></p>'
                         f'<p>{escape(row["failureAnalysis"] or "Owner-confirmed family retained." if row["visualCandidates"] else "No normalized candidate available.")}</p>'
                         f'<p>{escape(proposal["reason"])}. Experimental result before owner-label freeze: {escape(proposal["experimentalUngatedByOwnerBaseline"])}.</p>')
            for index, key in enumerate(row["visualCandidates"]):
                prefix = escape(row["sample"] + "/" + key)
                candidate = row["candidates"][key]
                parts.append(f'<h4>{escape(key)} — {"previous primary" if index == 0 else "alternative evidence from the same source"}</h4>'
                             f'<p>Previous crop result: {escape(candidate["previous"])} · QR views: {escape(", ".join(candidate["evidence"]["qr"]) or "none")} · '
                             f'Chip views: {escape(", ".join(candidate["evidence"]["wire"]) or "none")}</p>')
                qr_view = next(iter(candidate["evidence"]["qr"]), "gray")
                chip_view = next(iter(candidate["evidence"]["wire"]), "original")
                parts.append('<div class="grid">' + figure(prefix, "original-crop", "Original search crop") +
                             figure(prefix, "qr-"+qr_view, "QR overlay: "+qr_view) +
                             figure(prefix, "chip-"+chip_view, "Chip contour and dividers: "+chip_view) +
                             figure(prefix, "mask-"+chip_view+"-union", "Metallic color mask: "+chip_view) + '</div>')
                parts.append('<details><summary>Normalized image and enhanced crop comparisons</summary><div class="grid">' +
                             figure(prefix, "normalized", "Existing normalized image") +
                             ''.join(figure(prefix, view, view.replace("_", " ")) for view in
                                     ("white_balance", "illumination", "local_contrast", "gray", "clahe", "adaptive", "otsu", "scaled", "sharpened")) + '</div></details>')
                parts.append('<details><summary>All masks and detector overlays</summary><div class="grid">' +
                             ''.join(figure(prefix, "mask-"+view+"-"+space, f"{view} / {space}") for view in
                                     ("original", "white_balance", "illumination", "local_contrast", "reflection_aware")
                                     for space in ("HSV", "LAB", "union")) +
                             ''.join(figure(prefix, "qr-"+view, "QR / "+view) for view in
                                     ("gray", "clahe", "adaptive", "otsu", "scaled", "sharpened")) +
                             ''.join(figure(prefix, "chip-"+view, "Chip / "+view) for view in
                                     ("original", "white_balance", "illumination", "local_contrast", "reflection_aware")) +
                             '</div></details>')
            parts.append('''<div class="controls"><button class="confirm">Confirm proposed family</button>
<label>Actual family <select class="family"><option value="">Not reviewed</option><option value="wire">Chip (wire)</option>
<option value="qr">QR</option><option value="unknown">Unknown / other</option></select></label>
<label>Feature visually recognizable? <select class="visible"><option value="">Not reviewed</option>
<option value="yes">Yes</option><option value="no">No</option><option value="uncertain">Unsure</option></select></label></div>''')
            parts.append(f'<details><summary>All candidate measurements and failure evidence</summary><a href="{escape(row["sample"])}/results.json">Candidate diagnostics JSON</a></details></article>')
    parts.append('<h2 id="methods">Method comparison</h2><p>Evidence changes versus each detector’s original representation; these are unique source counts before side/orientation and conflict gates.</p>'
                 '<table><tr><th>Family / method</th><th>Positive sources</th><th>Gained</th><th>Lost</th></tr>')
    for m in report["methodComparison"]:
        parts.append('<tr>' + ''.join('<td>'+escape(x)+'</td>' for x in
                     (m["familyEvidence"]+" / "+m["method"], len(m["positiveSources"]),
                      ", ".join(m["gainedVersusControl"]) or "—", ", ".join(m["lostVersusControl"]) or "—")) + '</tr>')
    parts.append('</table><details><summary>Timing and regression totals</summary><pre>' +
                 escape(json.dumps(totals, indent=2)) + '</pre></details>')
    data = [{"sample": r["sample"], "sourceSha256": r["sourceSha256"],
             "proposal": r["proposal"]["decision"]} for r in report["sources"]]
    with (root/"review-data.js").open("x", encoding="utf-8") as file:
        file.write("globalThis.refinementSources=" + json.dumps(data).replace("<", "\\u003c") + ";")
    shutil.copyfile(Path(__file__).with_name("refinement-controls.js"), root/"refinement-controls.js")
    with (root/"index.html").open("x", encoding="utf-8") as file:
        file.write("\n".join(parts) + '<script src="review-data.js"></script><script src="refinement-controls.js"></script></html>')
