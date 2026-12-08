"""Generate the private comparative texture review."""
import html
import json
from pathlib import Path
import shutil


def render(root, report):
    esc = lambda value: html.escape(str(value), quote=True)
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; img-src 'self'; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>Chip / QR texture benchmark</title>
<style>
body{font:16px system-ui;margin:1.25rem;background:#edf2f7;color:#152f46}article,.chart{background:white;border-radius:10px;padding:1rem;margin:1rem 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.75rem}
figure{margin:0}img{width:100%;height:230px;object-fit:contain;background:#e1e8ed}
figcaption{font-size:.85rem}button,select{font:inherit;padding:.45rem;margin:.3rem}
.controls{background:#edf4fc;padding:.6rem}summary{cursor:pointer;padding:.5rem}nav{display:flex;gap:1rem;flex-wrap:wrap}
pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:430px;overflow:auto}
table{border-collapse:collapse;background:white}td,th{border:1px solid #acbac8;text-align:left;padding:.45rem}
.scale{display:inline-block;width:45%;background:#ddd;height:.65em}.scale b{display:block;height:100%}.wire{background:#ad6800}.qr{background:#1b68ac}
</style>
<h1>Chip / QR texture benchmark</h1>
<p>Fixed blue search window; green is the automatically proposed grayscale object. Chip uses the canonical ID <code>wire</code>. All results are development measurements. No owner label overrides were applied.</p>
<p>The attached photographs are qualitative references. The existing matching-name chip JPEG is included as a development sample; the QR attachment has no locally accessible raster and is not included in numerical scoring.</p>
<nav><a href="#uncertain">Previously uncertain</a><a href="#compare">Confirmed textures</a><a href="#regression">Confirmed sources</a><a href="#failure">Normalization failure</a><a href="#scores">Scores and charts</a></nav>
<button id="export">Export owner review JSON</button><output id="count">0 reviewed</output>''']

    def figure(sample, name, description):
        url = f"{sample}/{name}"
        return f'<figure><a href="{url}"><img loading="lazy" src="{url}" alt="{esc(description)}"></a><figcaption>{esc(description)}</figcaption></figure>'

    for section, title, condition in (
        ("uncertain", "Previously uncertain sources", lambda r: not r["label"] and r["primary"]),
        ("regression", "Owner-confirmed regression sources", lambda r: r["label"]),
        ("failure", "Normalization failure", lambda r: not r["primary"]),
    ):
        parts.append(f'<h2 id="{section}">{title}</h2>')
        for row in filter(condition, report["sources"]):
            name = row["sample"]
            parts.append(f'<article data-source="{name}"><h3>{name}</h3><p>Previous: {esc(row["previous"])}'
                         f' · Owner label: {esc(row["label"] or "not supplied")} · '
                         f'Rear / upright evidence: {row["rear"]} / {row["upright"]}</p>')
            parts.append('<table><tr><th>Analysis window</th><th>Texture (E)</th><th>Texture + support (F)</th></tr>')
            for mode, decisions in row["sourceDecisions"].items():
                parts.append(f'<tr><td>{mode}</td>'+''.join(
                    f'<td><strong>{esc(decisions[m]["decision"])}</strong><br>{esc(decisions[m]["reason"])}</td>'
                    for m in "EF")+'</tr>')
            parts.append('</table>')
            if row["primary"]:
                candidate = row["candidates"][row["primary"]]
                parts.append('<div class="grid">'+figure(name,"card.jpg","Normalized image • blue search / green object")+
                             figure(name,"full-rgb.png","Approved search crop")+
                             (figure(name,"object-rgb.png","Automatic grayscale object crop")
                              if candidate["object"] else "<p>No eligible automatic object envelope.</p>")+'</div>')
                for mode in row["sourceDecisions"]:
                    if not candidate[mode]:
                        continue
                    parts.append(f'<details><summary>{mode}: grayscale, Canny, LBP, FFT and components</summary><div class="grid">'+''.join(
                        figure(name,f"{mode}-{kind}.png",label) for kind,label in
                        (("gray","Grayscale"),("edge","Canny edges"),("lbp","LBP pattern classes"),
                         ("fft","Log FFT power"),("components","Connected component labels")))+
                        '</div><pre>'+esc(json.dumps(candidate[mode]["features"],indent=2))+'</pre></details>')
            parts.append('<details><summary>Independent methods and candidate consistency</summary><pre>'+
                         esc(json.dumps({"sourceDecisions": row["sourceDecisions"],"consistency": row["consistency"],
                                         "methodSeconds": row["methodSeconds"]},indent=2))+'</pre></details>')
            parts.append('''<div class="controls"><button class="confirm">Confirm proposed family</button>
<label>Actual family <select class="family"><option value="">Not reviewed</option><option value="wire">Chip</option>
<option value="qr">QR</option><option value="unknown">Unknown / other</option></select></label>
<label>Feature recognizable? <select class="visible"><option value="">Not reviewed</option><option value="yes">Yes</option>
<option value="no">No</option><option value="uncertain">Unsure</option></select></label></div></article>''')
    parts.append('<h2 id="compare">Confirmed textures side by side</h2><div class="grid">')
    for family in ("wire", "qr"):
        parts.append('<section><h3>'+("Chip" if family=="wire" else "QR")+'</h3><div class="grid">')
        for row in report["sources"]:
            if row["label"]==family:
                loc = row["candidates"][row["primary"]]["object"]
                parts.append(figure(row["sample"],"object-rgb.png" if loc else "full-rgb.png",
                                    row["sample"]+(" · automatic object" if loc else " · full window, no object")))
        parts.append('</div></section>')
    parts.append('</div><h2 id="scores">Scores and feature separation</h2><p>Leave-one-source-out on the seven owner labels. “Lost” includes incorrect labels and abstentions. Extra proposals on unlabeled sources are not evidence of accuracy. Timings are method-inclusive and reuse shared computation; do not sum them as elapsed time.</p>')
    for mode, methods in report["summary"].items():
        parts.append(f'<h3>{mode}</h3><table><tr><th>Method</th><th>Decisions</th><th>Correct / 7</th><th>Wrong</th><th>Lost</th><th>New</th><th>Variable sources</th><th>Seconds</th></tr>')
        for name,result in methods.items():
            parts.append('<tr>'+''.join(f'<td>{esc(value)}</td>' for value in (name,result["counts"],result["correct"],
                         len(result["wrong"]),len(result["lost"]),len(result["new"]),result["variableSources"],
                         round(result["seconds"],3)))+'</tr>')
        parts.append('</table>')
        for metric, entries in report["separation"][mode].items():
            maximum = max((x["value"] for x in entries), default=1) or 1
            parts.append(f'<div class="chart"><h4>{mode} · {metric}</h4>')
            for entry in sorted(entries,key=lambda x:(x["family"],x["source"])):
                parts.append(f'<div>{entry["source"]} · {entry["family"]} <span class="scale">'
                             f'<b class="{entry["family"]}" style="width:{100*entry["value"]/maximum:.3f}%"></b></span> '
                             f'{entry["value"]:.4g}</div>')
            parts.append('</div>')
    parts.append('<p><a href="texture-results.json">All candidate features, decisions, timings and transformed-copy probes (private JSON)</a></p>')
    rows = [{"sample":r["sample"],"sourceSha256":r["sha256"],
             "proposal":{"qr":"QR-type","wire":"Chip / wire-type"}.get(
                 r["sourceDecisions"]["full"]["F"]["decision"],r["sourceDecisions"]["full"]["F"]["decision"])}
            for r in report["sources"]]
    with (root/"review-data.js").open("x",encoding="utf-8") as file:
        file.write("globalThis.refinementSources="+json.dumps(rows).replace("<","\\u003c")+";")
    controls = Path(__file__).with_name("refinement-controls.js").read_text(encoding="utf-8")
    with (root/"controls.js").open("x",encoding="utf-8") as file:
        file.write(controls.replace("owner-chip-qr-refinement-review","owner-chip-qr-texture-review"))
    with (root/"index.html").open("x",encoding="utf-8") as file:
        file.write("\n".join(parts)+'<script src="review-data.js"></script><script src="controls.js"></script></html>')
