"""Private local family/layout confirmation page; no external resources."""
import html
import json


def render(root,report,filename="index.html"):
    esc=lambda value:html.escape(str(value),quote=True)
    labels={"wire":"کارت سیم‌دار","qr":"کارت دارای QR","unknown":"نامشخص"}
    summaries=report["methodSummary"]
    parts=['''<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>بازبینی نوع و چیدمان کارت خودرو</title><style>
body{font:15px Tahoma,Arial;margin:20px;background:#f1f5f9;color:#142d46}h1{font-size:24px}h2{font-size:21px}
.warning{background:#fff0d4;border-right:5px solid #d78300;padding:12px;line-height:1.9}
article{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:12px;margin:15px 0}
.triple{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
figure{margin:0}img{width:100%;height:265px;object-fit:contain;background:#e2e8f0}figcaption{font-size:13px;margin:5px}
button,select,input{font:inherit;padding:7px;margin:4px;border:1px solid #aebdcd;border-radius:6px;max-width:100%}button{cursor:pointer;background:#edf4ff}
.reviewed{border-right:6px solid #07864a}summary{cursor:pointer;padding:7px}pre{direction:ltr;white-space:pre-wrap;overflow-wrap:anywhere;max-height:450px;overflow:auto}
table{width:100%;border-collapse:collapse;background:white}td,th{border:1px solid #cbd5e1;padding:7px;text-align:right}
nav a{display:inline-block;padding:8px;color:#14549d}.controls{background:#f8fafc;padding:7px;border-radius:6px}
.state{color:#715000;font-size:13px}.badge{display:inline-block;background:#d9eaff;padding:5px;border-radius:5px}
@media(max-width:850px){.triple{grid-template-columns:1fr}img{height:300px}}
</style><h1>بازبینی نوع و چیدمان کارت خودرو</h1>
<div class="warning">این پیشنهادها آزمایشی‌اند؛ امتیازها احتمال یا درصد اطمینان معتبر نیستند.
وجود QR به‌تنهایی چیدمان یکسان را اثبات نمی‌کند؛ نبود QR به معنی سیم‌دار بودن نیست.
«سیم‌دار» در این آزمایش با الگوی مثبت صفحه تماس قطعه‌بندی‌شده بررسی شده، نه با نبود QR.
هیچ OCR، رمزگشایی QR، تعریف کادر جدید یا فعال‌سازی عملیاتی انجام نشده است.</div>
<nav><a href="#annotated">مرجع حاشیه‌نویسی‌شده</a><a href="#wire">سیم‌دار</a><a href="#qr">QR</a><a href="#unknown">نامشخص</a><a href="#failed">خطای نرمال‌سازی</a></nav>
<button id="export">ذخیره JSON تأییدهای مالک</button><span id="reviewCount">۰ تأیید</span>
<p>با یک کلیک پیشنهاد را تأیید کنید یا نوع درست را انتخاب کنید. چیدمان جدید را در صورت نیاز نام‌گذاری کنید.
علامت «تصویر استاندارد نامناسب» تنها برای بررسی طبقه‌بندی است؛ الگوریتم نرمال‌سازی را تغییر نمی‌دهد.</p>''']
    parts.append('<h2>مقایسه روش‌ها — شمارش در سطح منبع، نه تعداد کاندیدا</h2><table><tr><th>روش</th><th>خانواده‌ها</th><th>وضعیت‌ها</th><th>زمان مستقل (ثانیه)</th><th>زمان با وابستگی‌ها</th></tr>')
    for method,summary in summaries.items():
        parts.append('<tr>'+''.join('<td>'+esc(value)+'</td>' for value in (method,json.dumps(summary["proposedFamilyCounts"]),
                     json.dumps(summary["statusCounts"]),round(summary["secondsExclusive"],3),
                     round(summary.get("secondsDependencyInclusive",summary["secondsExclusive"]),3)))+'</tr>')
    parts.append('</table><p>A: هندسه QR · B: سه نشانگر QR و الگوی صفحه تماس · C: نوارهای ثابت برچسب چاپی · D: ترکیب با امکان خودداری از تصمیم</p>')
    parts.append(f'<p>منبع یکتا: {report.get("uniqueSourceImages",len(report["sources"]))} · '
                 f'پشت کارت با جهت قابل بررسی: {report.get("suitableRearSourceImages","fixture")} · '
                 f'خطای نرمال‌سازی آزمایشی: {report.get("normalizationFailureSources",0)} · '
                 f'توافق کامل روش‌ها: {report.get("allMethodStatusAndFamilyAgreementSources","fixture")}</p>'
                 '<p><small>زمان‌ها شامل خواندن فایل، ساخت تصاویر، آزمون حساسیت یا بررسی QR عکس اصلی نیستند. '
                 'زمان وابستگی D شامل A+B+C و ترکیب است. ردشدگی‌های خط لوله اصلی همچنان جداگانه حفظ شده‌اند.</small></p>')
    association=report["roiAssociation"]
    parts.append('<article id="annotated"><h2>مرجع موجود و ارتباط پیشنهادی ROI</h2><div class="triple"><figure>'
                 '<img src="rear-qr-candidate-v1-prototype/reference.png"><figcaption>مرجع دقیق PNG مالک؛ بایت‌ها دست‌نخورده</figcaption></figure>'
                 '<div><p>پیشنهاد خانواده: QR · شناسه چیدمان پیشنهادی: <code>rear-qr-candidate-v1</code></p>'
                 '<p>این ارتباط در انتظار تأیید شماست. شناسه اصلی فایل حاشیه‌نویسی تغییر نکرده است.</p>'
                 '<p>هفت کادر، چهار فیلد «وجود ندارد»، جهت‌های خواندن، وضعیت قبلی و هم‌پوشانی ۴ پیکسلی سیستم/تیپ حفظ شده‌اند.</p>'
                 '<label><input id="association" type="checkbox"> ارتباط این ROI با چیدمان پیشنهادی QR را تأیید می‌کنم</label></div>'
                 '<details><summary>شواهد و وضعیت اصلی</summary><pre>'+esc(json.dumps(association,ensure_ascii=False,indent=2))+'</pre></details></div></article>')
    if "classificationAtExactAnnotatedReference" in association:
        exact=association["classificationAtExactAnnotatedReference"]
        if all(exact[m]["status"]!="Identified" for m in "AB"):
            parts.append('<p class="warning">در کاندیدای دقیق مرجع حاشیه‌نویسی، A و B هندسه QR را تشخیص ندادند. '
                         'پیشنهاد QR برای این کاندیدا از مشاهده بصری و خودتطابق C است؛ کاندیداهای دیگر همین منبع شواهد A/B دارند. '
                         'این محدودیت را هنگام تأیید ارتباط ROI در نظر بگیرید.</p>')
    parts.append('<h2>مراجع پیشنهادی برای چیدمان‌ها — هنوز حاشیه‌نویسی دوم شروع نشده</h2>')
    for rec in report["referenceRecommendations"]:
        family=rec["family"];folder=rec["templateId"]+"-prototype"
        parts.append('<details><summary>'+esc(labels.get(family,family))+' · '+esc(rec["reference"]["sample"])+'</summary>'
                     '<img src="'+folder+'/reference.png"><p>مرجع پیشنهادی است، نه چیدمان تأییدشده.</p>'
                     f'<label><input type="checkbox" class="referenceApproval" data-template="{esc(rec["templateId"])}">این مرجع برای این خانواده/چیدمان مناسب است</label></details>')
    groups={"wire":[],"qr":[],"unknown":[],"failed":[]}
    for row in report["sources"]:
        d=row["methods"]["D"]
        group="failed" if row["normalizationStatus"]=="Normalization failed" else d["proposedFamily"] if d["status"]=="Identified" and d["proposedFamily"] in ("qr","wire") else "unknown"
        groups[group].append(row)
    group_names={"wire":"کارت سیم‌دار — پیشنهاد آزمایشی","qr":"کارت دارای QR — پیشنهاد آزمایشی",
                 "unknown":"نامشخص / شواهد مبهم یا متناقض","failed":"خطای نرمال‌سازی"}
    for group,rows in groups.items():
        parts.append(f'<h2 id="{group}">{group_names[group]} ({len(rows)})</h2>')
        for row in rows:
            sample=esc(row["sample"]);d=row["methods"]["D"]
            parts.append(f'<article data-source="{sample}"><h3>{sample} · {esc(row["sourceFilename"])}</h3>'
                         f'<p class="badge">{esc(labels.get(d["proposedFamily"],d["proposedFamily"]))} · {esc(d["status"])} · {esc(d["proposedLayoutId"] or "چیدمان دقیق تعیین نشده")}</p>'
                         f'<p>سمت ثبت‌شده: {esc(row["detectedSide"])} · کاندیداهای نرمال‌سازی: {row["candidateCount"]}</p><div class="triple">'
                         f'<figure><a href="{sample}/original.jpg"><img loading="lazy" src="{sample}/original-thumb.jpg"></a><figcaption>عکس اصلی؛ تنها نمایش کوچک شده</figcaption></figure>')
            if row["selectedCandidate"]:
                parts.append(f'<figure><a href="{sample}/normalized.png"><img loading="lazy" src="{sample}/normalized-thumb.jpg"></a><figcaption>کاندیدای استاندارد موجود · {esc(row["selectedCandidate"]["id"])}</figcaption></figure>'
                             f'<figure><a href="{sample}/visual-evidence.png"><img loading="lazy" src="{sample}/evidence-thumb.jpg"></a><figcaption>قرمز: A هندسه QR · نارنجی: B الگوی ثابت · آبی: C برچسب ثابت</figcaption></figure>')
            else:
                parts.append('<p>هیچ کاندیدای استانداردی موجود نیست. شواهد QR عکس اصلی صرفاً تشخیصی است؛ این مورد شکست طبقه‌بندی محسوب نمی‌شود.</p>')
            parts.append('</div><table><tr><th>روش</th><th>خانواده / چیدمان</th><th>وضعیت</th><th>دلیل</th></tr>')
            for method,r in row["methods"].items():
                parts.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in (method,r["proposedFamily"]+" / "+str(r["proposedLayoutId"]),r["status"],r["reason"]))+'</tr>')
            parts.append('</table><div class="controls">'
                         '<button class="confirm">تأیید پیشنهاد نوع کارت</button>'
                         '<select class="family" aria-label="نوع صحیح کارت"><option value="">هنوز بررسی نشده</option value="wire">سیم‌دار</option><option value="qr">دارای QR</option><option value="unknown">نامشخص</option></select>'
                         '<button class="unknown">نامشخص</button>'
                         '<input class="variant" placeholder="نام چیدمان / گونه جدید (اختیاری)" maxlength="80" aria-label="گونه چاپی">'
                         '<label><input class="unsuitable" type="checkbox"> تصویر استاندارد انتخاب‌شده برای طبقه‌بندی نامناسب است</label>'
                         '<span class="state">در انتظار بررسی مالک</span></div>')
            parts.append('<details><summary>روش‌ها، شواهد، امتیازهای خام و سازگاری همه کاندیداها</summary><pre>'+
                         esc(json.dumps({k:v for k,v in row.items() if k not in ("sourceFilename","sourceSha256")},ensure_ascii=False,indent=2))+'</pre></details></article>')
    parts.append('<details><summary>گونه‌های اضافی و محدودیت‌ها</summary><pre>'+
                 esc(json.dumps(report["observedVariantWarnings"],ensure_ascii=False,indent=2))+
                 '</pre><p>بانک‌های C از همین داده‌های توسعه ساخته شده‌اند و ممکن است روی خودمرجع تطابق بالایی بدهند. '
                 'این آزمایش دقت مستقل یا تطابق ناحیه‌های داده را اندازه نمی‌گیرد. تأیید خانواده جای تأیید چیدمان، هندسه و ROI را نمی‌گیرد.</p></details>')
    sensitivity_path=root/"reference-sensitivity.json"
    if sensitivity_path.is_file():
        sensitivity=json.loads(sensitivity_path.read_text(encoding="utf-8"))
        parts.append('<details><summary>آزمون حساسیت روی همان مراجع (نه اعتبارسنجی مستقل)</summary>'
                     '<table><tr><th>مرجع / تغییر</th><th>A</th><th>B</th><th>C</th><th>D</th></tr>')
        for item in sensitivity:
            parts.append('<tr><td>'+esc(item["reference"]+" / "+item["variation"])+'</td>'+
                         ''.join('<td>'+esc(item["methods"][m]["status"]+":"+item["methods"][m]["proposedFamily"])+'</td>' for m in "ABCD")+'</tr>')
        parts.append('</table><p>پایداری در تغییر روشنایی، محوشدگی، جابه‌جایی و کاهش اندازه روی خود مرجع، '
                     'تعمیم به کارت‌های دیگر یا دقت طبقه‌بندی را اثبات نمی‌کند.</p></details>')
    ui_data={"schemaVersion":"owner-card-layout-classifications/1",
             "sources":[{"sample":r["sample"],"sourceFilename":r["sourceFilename"],"sourceSha256":r["sourceSha256"],
                         "detectedSide":r["detectedSide"],"proposed":r["methods"]["D"],
                         "selectedCandidateId":r["selectedCandidate"]["id"] if r["selectedCandidate"] else None} for r in report["sources"]],
             "roiAssociation":{k:association[k] for k in ("originalTemplateId","annotationSha256","proposedTemplateId","proposedFamily")},
             "recommendations":report["referenceRecommendations"]}
    # External local JSON script avoids inline JS/CSP relaxation and payload '<' injection.
    config_name="review-data-test.js" if filename!="index.html" else "review-data.js"
    text="globalThis.classificationReviewData="+json.dumps(ui_data,ensure_ascii=True).replace("<","\\u003c")+";\n"
    with (root/config_name).open("x",encoding="utf-8") as file:file.write(text)
    parts.append(f'<script src="{config_name}"></script><script src="review-controls.js"></script></html>')
    with (root/filename).open("x",encoding="utf-8") as file:file.write("\n".join(parts))
