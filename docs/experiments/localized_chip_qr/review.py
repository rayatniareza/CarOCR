"""Crop-first private review of the common classification window."""
import html
import json


def render(root,report):
    esc=lambda v:html.escape(str(v),quote=True)
    summary=report["summary"];region=report["searchRegion"]
    names={"Chip / wire-type":"کارت تراشه‌دار (wire)","QR-type":"کارت دارای QR",
           "Ambiguous":"مبهم","Unknown":"نامشخص","Normalization failed":"خطای نرمال‌سازی"}
    parts=['''<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>تشخیص موضعی تراشه یا QR کارت خودرو</title><style>
body{font:15px Tahoma,Arial;margin:18px;background:#f1f5f9;color:#142d46}h1{font-size:24px}h2{font-size:21px}
.warning{background:#fff1d7;padding:12px;border-right:5px solid #d78300;line-height:1.9}
article{background:white;border:1px solid #cbd5e1;border-radius:9px;padding:12px;margin:17px 0}
.primary{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;background:#f3f6fa;padding:9px;border-radius:8px}
.primary img{height:310px;max-width:100%;width:100%;object-fit:contain;background:#e1e7ee}
.context,.masks{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:10px 0}
.context img{height:180px;width:100%;object-fit:contain;background:#e1e7ee}.masks img{height:190px;width:100%;object-fit:contain;background:#333}
figure{margin:0}figcaption{font-size:13px;margin:5px 0}.badge{display:inline-block;background:#dcecff;padding:6px;border-radius:6px}
table{width:100%;border-collapse:collapse}td,th{border:1px solid #cbd5e1;padding:7px;text-align:right}
button,select{font:inherit;padding:8px;margin:4px;border:1px solid #aebdcd;border-radius:6px;background:#f5f8fc;cursor:pointer}
summary{cursor:pointer;padding:7px}pre{direction:ltr;white-space:pre-wrap;overflow-wrap:anywhere;max-height:430px;overflow:auto}
nav a{display:inline-block;padding:8px;color:#14549d}.controls{background:#f5f8fb;padding:8px}.reviewed{border-right:6px solid #008448}.state{font-size:13px;color:#705000}
@media(max-width:850px){.primary,.context,.masks{grid-template-columns:1fr}}
</style><h1>تشخیص موضعی تراشه فلزی یا QR</h1>
<div class="warning">منظور از wire همان تراشه تماس فلزی شبیه SIM است، نه سیم یا آنتن.
شناسه خانواده‌ها تغییر نکرده است. فقط وجود شواهد مثبت تراشه یا QR بررسی می‌شود؛ نبود QR به معنی تراشه نیست.
خانواده کارت از چیدمان دقیق چاپی جداست. هیچ OCR، رمزگشایی QR، تغییر نرمال‌سازی یا کادر اطلاعاتی انجام نشده است.</div>''']
    parts.append('<p>پنجره مشترک (x,y,width,height) روی بوم ۱۶۰۰×۱۰۰۰: <code dir="ltr">'+esc(region["pixelXYWH"])+
                 '</code> · مختصات نسبی: <code dir="ltr">'+esc(region["normalizedXYWH"])+'</code></p>'
                 '<label><input id="approveSearch" type="checkbox">این پنجره مشترک برای بررسی تراشه/QR مناسب است</label>'
                 '<p><button id="export">ذخیره JSON نظر مالک</button><span id="reviewCount">۰ بررسی</span></p>'
                 '<nav><a href="#chip">تراشه‌دار</a><a href="#qr">QR</a><a href="#ambiguous">مبهم</a><a href="#unknown">نامشخص</a><a href="#failed">خطای نرمال‌سازی</a></nav>')
    parts.append('<details><summary>خلاصه مقایسه روش قبلی و روش‌های موضعی</summary><pre>'+
                 esc(json.dumps(summary,ensure_ascii=False,indent=2))+'</pre>'
                 '<p>این اعداد دقت نیستند. برچسب تأییدشده برای تک‌تک منابع هنوز ارائه نشده است؛ کاندیداهای یک عکس نمونه مستقل نیستند.</p></details>')
    parts.append('<details><summary>مبنای پنجره و آستانه‌های رنگ/هندسه</summary><pre>'+
                 esc(json.dumps({"search":region,"configuration":report["configuration"]},ensure_ascii=False,indent=2))+'</pre></details>')

    def asset_view(asset,context=False,sample=None):
        prefix=esc(asset["folder"])
        text=('<p>کاندیدای نمایش‌داده‌شده: '+esc(asset["candidateId"])+' · تصمیم همین کاندیدا: '+
              esc(asset["candidateFamilyDecision"]["decision"])+'</p>')
        text+=f'<div class="primary"><figure><a href="{prefix}/search-region.png"><img loading="lazy" src="{prefix}/search-region.png"></a><figcaption>برش دقیق پنجره مشترک — تصویر اصلیِ مقایسه</figcaption></figure>'
        text+=f'<figure><a href="{prefix}/detected-evidence.png"><img loading="lazy" src="{prefix}/detected-evidence.png"></a><figcaption>بنفش: هندسه/نشانگر QR · سبز: کانتور تراشه · آبی: خطوط تقسیم تماس</figcaption></figure></div>'
        text+=f'<div class="masks"><figure><img loading="lazy" src="{prefix}/mask-hsv.png"><figcaption>ماسک HSV</figcaption></figure>'
        text+=f'<figure><img loading="lazy" src="{prefix}/mask-lab.png"><figcaption>ماسک LAB با سازگاری روشنایی/رنگ پس‌زمینه</figcaption></figure>'
        text+=f'<figure><img loading="lazy" src="{prefix}/mask-union.png"><figcaption>اجتماع ماسک‌ها؛ رنگ به‌تنهایی شواهد کافی نیست</figcaption></figure></div>'
        if context:
            text+=f'<details><summary>عکس اصلی، تصویر استاندارد و پنجره روی کارت</summary><div class="context"><figure><a href="{esc(sample)}/original.jpg"><img loading="lazy" src="{esc(sample)}/original-thumb.jpg"></a><figcaption>اصل عکس</figcaption></figure>'
            text+=f'<figure><a href="{prefix}/normalized.png"><img loading="lazy" src="{prefix}/normalized-thumb.jpg"></a><figcaption>کاندیدای استاندارد موجود و بدون تغییر</figcaption></figure>'
            text+=f'<figure><a href="{prefix}/common-search-overlay.png"><img loading="lazy" src="{prefix}/common-search-thumb.jpg"></a><figcaption>مستطیل مشترک طبقه‌بندی؛ نه ROI استخراج فیلد</figcaption></figure></div></details>'
        return text

    groups={"chip":[],"qr":[],"ambiguous":[],"unknown":[],"failed":[]}
    mapping={"Chip / wire-type":"chip","QR-type":"qr","Ambiguous":"ambiguous","Unknown":"unknown","Normalization failed":"failed"}
    for row in report["sources"]:groups[mapping[row["combined"]["decision"]]].append(row)
    for group,rows in groups.items():
        decision=next(d for d,g in mapping.items() if g==group)
        parts.append(f'<h2 id="{group}">{names[decision]} ({len(rows)})</h2>')
        for row in rows:
            sample=esc(row["sample"]);combined=row["combined"]
            parts.append(f'<article data-source="{sample}"><h3>{sample} · {esc(row["sourceFilename"])}</h3>'
                         f'<p class="badge">{esc(names[combined["decision"]])} · family: {esc(combined["family"])}</p>'
                         f'<p>{esc(combined["reason"])}</p><p>سمت ثبت‌شده: {esc(row["detectedSideEvidence"])} · جهت قائم تثبیت‌شده: {esc(row["uprightOrientationEstablished"])}</p>')
            if row["visualAssets"]:
                parts.append(asset_view(row["visualAssets"][0],True,row["sample"]))
                for other in row["visualAssets"][1:]:
                    parts.append('<details><summary>شواهد مثبت از کاندیدای دیگر همین عکس — نمونه مستقل نیست</summary>'+asset_view(other)+'</details>')
            else:
                parts.append(f'<img style="max-height:240px" src="{sample}/original-thumb.jpg"><p>کاندیدای استانداردی موجود نیست؛ پنجره مختصات استاندارد روی عکس خام اعمال نشده است.</p>')
            previous=row["previousCombined"]
            parts.append('<table><tr><th>قبلی (D)</th><th>QR موضعی</th><th>تراشه موضعی</th><th>ترکیبی</th></tr><tr>')
            values=[previous["proposedFamily"]+" / "+previous["status"],
                    row.get("localizedMethods",{}).get("localizedQR",{}).get("family","fixture"),
                    row.get("localizedMethods",{}).get("localizedChip",{}).get("family","fixture"),
                    combined["family"]+" / "+combined["decision"]]
            parts.extend('<td>'+esc(value)+'</td>' for value in values);parts.append('</tr></table>')
            parts.append('<div class="controls"><button class="confirm">تأیید پیشنهاد</button>'
                         '<select class="family" aria-label="خانواده صحیح"><option value="">هنوز بررسی نشده</option><option value="wire">تراشه‌دار (wire)</option><option value="qr">دارای QR</option><option value="ambiguous">مبهم</option><option value="unknown">نامشخص</option></select>'
                         '<button class="unknown">نامشخص</button><label><input class="unsuitable" type="checkbox"> کاندیدای اصلی استاندارد نامناسب است</label>'
                         '<span class="state">در انتظار بررسی مالک</span></div>')
            parts.append('<details><summary>شواهد، زمان‌ها، امتیازها و پایداری تمام کاندیداها</summary><pre>'+
                         esc(json.dumps({k:v for k,v in row.items() if k not in ("sourceFilename","sourceSha256")},ensure_ascii=False,indent=2))+'</pre></details></article>')
    sensitivity_path=root/"reference-sensitivity.json"
    if sensitivity_path.is_file():
        parts.append('<details><summary>آزمون حساسیت به روشنایی، تعادل سفید، تاری و بازتاب — همان تصاویر توسعه</summary><pre>'+
                     esc(sensitivity_path.read_text(encoding="utf-8"))+'</pre></details>')
    parts.append('<p>خانواده پیشنهادی تأیید چیدمان چاپی، موقعیت فیلدها یا پذیرش عملیاتی نیست. برای ادامه منتظر نظر مالک می‌مانیم.</p>')
    data={"schemaVersion":"owner-localized-chip-qr-classifications/1","searchRegion":region,
          "sources":[{"sample":r["sample"],"sourceFilename":r["sourceFilename"],"sourceSha256":r["sourceSha256"],
                      "detectedSideEvidence":r["detectedSideEvidence"],
                      "orientationEstablished":r["uprightOrientationEstablished"],
                      "selectedCandidateId":r["primaryCandidateId"],"proposed":r["combined"]} for r in report["sources"]]}
    with (root/"review-data.js").open("x",encoding="utf-8") as file:
        file.write("globalThis.localizedReviewData="+json.dumps(data,ensure_ascii=True).replace("<","\\u003c")+";\n")
    parts.append('<script src="review-data.js"></script><script src="controls.js"></script></html>')
    with (root/"index.html").open("x",encoding="utf-8") as file:file.write("\n".join(parts))
