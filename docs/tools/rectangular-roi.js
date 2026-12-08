"use strict";
// Simplified normalized-only workflow. Pixel-edge mapping follows annotate-card.js.
// No OCR, manual image geometry, inferred ROIs, or third-party resources.
(() => {
  const $ = id => document.getElementById(id);
  const definitions = [
    ["usage","کاربری"],["system","سیستم"],["type","تیپ"],["model_year","مدل"],
    ["capacity","ظرفیت"],["fuel_type","نوع سوخت"],["color","رنگ"],
    ["engine_number","شماره موتور"],["chassis_number","شماره شاسی"],
    ["body_number","شماره اتاق"],["serial_number","شماره مسلسل"]
  ];
  const keys = definitions.map(d => d[0]), canvas = $("surface"), ctx = canvas.getContext("2d");
  const stage = $("stage"), crop = $("crop"), clone = v => JSON.parse(JSON.stringify(v));
  let session, image, fields = {}, selected = keys[0], approved = false;
  let scale = 1, autoFit = true, gesture = null, forceDraw = false, undo = [], redo = [], dirty = false, saving = false;
  const blank = () => Object.fromEntries(keys.map(k => [k,{status:"undefined",readingOrientationDegreesCCW:0}]));
  const snapshot = () => ({fields:clone(fields),selected,approved});
  const tell = text => { $("message").textContent = text; };
  function remember(before) {
    if (JSON.stringify(before) === JSON.stringify(snapshot())) return;
    undo.push(before); if (undo.length > 100) undo.shift();
    redo = []; dirty = true;
  }
  function restore(value) {
    fields = clone(value.fields); selected = value.selected; approved = value.approved;
    gesture = null; forceDraw = false; paint();
  }
  function progress() { return keys.filter(k => fields[k].status !== "undefined").length; }
  function nextUndefined() {
    const index = keys.indexOf(selected);
    selected = [...keys.slice(index+1),...keys.slice(0,index+1)].find(k => fields[k].status === "undefined") || selected;
  }
  function choose(key) { if (gesture) return; selected = key; forceDraw = false; paint(); }
  function handles(r) {
    const {x,y,width:w,height:h} = r;
    return [[x,y],[x+w/2,y],[x+w,y],[x+w,y+h/2],[x+w,y+h],[x+w/2,y+h],[x,y+h],[x,y+h/2]];
  }
  function point(e) {
    const bounds = canvas.getBoundingClientRect();
    return {x:Math.max(0,Math.min(image.width,Math.round((e.clientX-bounds.left)*image.width/bounds.width))),
      y:Math.max(0,Math.min(image.height,Math.round((e.clientY-bounds.top)*image.height/bounds.height)))};
  }
  function contains(r,p) { return p.x >= r.x && p.x <= r.x+r.width && p.y >= r.y && p.y <= r.y+r.height; }
  function cropPreview() {
    const field = fields[selected], r = field.rectangle;
    $("previewTitle").textContent = definitions.find(d => d[0] === selected)[1];
    crop.hidden = !r;
    if (!r) {
      $("previewHint").textContent = field.status === "not_present" ? "در این کارت وجود ندارد." : "با کشیدن ماوس، کادر مقدار این فیلد را مشخص کنید.";
      return;
    }
    // Exact integer pixel crop, unaffected by display zoom or field reading angle.
    crop.width = r.width; crop.height = r.height;
    const c = crop.getContext("2d"); c.imageSmoothingEnabled = false;
    c.drawImage(image,r.x,r.y,r.width,r.height,0,0,r.width,r.height);
    $("previewHint").textContent = `${r.width} × ${r.height} پیکسل — جهت خواندن جداگانه ذخیره می‌شود.`;
  }
  function paint() {
    if (!image) return;
    ctx.clearRect(0,0,canvas.width,canvas.height); ctx.drawImage(image,0,0);
    const show = keys.filter(k => fields[k].rectangle && (!$("hideOthers").checked || k === selected));
    show.sort((a,b) => Number(a === selected)-Number(b === selected));
    for (const key of show) {
      const r = fields[key].rectangle, active = key === selected;
      ctx.strokeStyle = active ? "#0064ed" : "#008044"; ctx.fillStyle = active ? "#0064ed18" : "#00804408";
      ctx.lineWidth = (active ? 3 : 1.5)/scale;
      ctx.fillRect(r.x,r.y,r.width,r.height); ctx.strokeRect(r.x,r.y,r.width,r.height);
      ctx.font = `${13/scale}px Tahoma`; ctx.textAlign = "right";
      const label = definitions.find(d => d[0] === key)[1];
      const labelWidth = ctx.measureText(label).width+8/scale;
      const labelY = Math.max(19/scale,r.y);
      ctx.fillStyle = active ? "#0059bd" : "#006f3b";
      ctx.fillRect(Math.max(0,r.x+r.width-labelWidth),labelY-19/scale,labelWidth,19/scale);
      ctx.fillStyle = "white"; ctx.fillText(label,r.x+r.width-3/scale,labelY-4/scale);
      if (active) for (const [x,y] of handles(r)) {
        ctx.fillStyle = "white"; ctx.fillRect(x-5/scale,y-5/scale,10/scale,10/scale);
        ctx.strokeRect(x-5/scale,y-5/scale,10/scale,10/scale);
      }
    }
    $("fields").replaceChildren(...definitions.map(([key,label]) => {
      const b = document.createElement("button"), field = fields[key];
      b.className = "field"+(selected === key ? " active" : "")+
        (field.status === "defined" ? " done" : field.status === "not_present" ? " absent" : "");
      b.dataset.field = key; b.setAttribute("aria-pressed",String(key === selected));
      const title = document.createElement("span"); title.textContent = label;
      const state = document.createElement("span");
      state.textContent = field.status === "defined" ? "✓" : field.status === "not_present" ? "نیست" : "○";
      b.append(title,state); b.onclick = () => choose(key); return b;
    }));
    $("reading").value = fields[selected].readingOrientationDegreesCCW;
    $("approve").checked = approved;
    $("undo").disabled = !undo.length || !!gesture;
    $("redo").disabled = !redo.length || !!gesture;
    $("save").disabled = saving || !!gesture;
    $("progress").textContent = `${progress()} از ${keys.length} فیلد تعیین شده`;
    cropPreview();
  }
  function setZoom(value, fit = false) {
    if (!image || gesture) return;
    scale = Math.max(.1,Math.min(4,value)); autoFit = fit;
    canvas.style.width = image.width*scale+"px"; canvas.style.height = image.height*scale+"px";
    $("zoomLabel").textContent = Math.round(scale*100)+"%"; paint();
  }
  function fit() {
    if (image) { setZoom(Math.min((stage.clientWidth-16)/image.width,(stage.clientHeight-16)/image.height),true);
      stage.scrollLeft = stage.scrollTop = 0; }
  }
  function cancelGesture() {
    if (!gesture) return;
    const before = gesture.before; gesture = null;
    if (before) restore(before);
  }
  canvas.addEventListener("pointerdown",e => {
    if (!image || e.button !== 0 || gesture || saving) return;
    e.preventDefault(); const p = point(e), before = snapshot();
    if (e.altKey) {
      gesture = {kind:"pan",client:[e.clientX,e.clientY],scroll:[stage.scrollLeft,stage.scrollTop]};
    } else {
      let r = fields[selected].rectangle, handle = -1;
      if (r && !forceDraw) handle = handles(r).findIndex(([x,y]) => Math.hypot(x-p.x,y-p.y) <= 10/scale);
      if (!forceDraw && handle < 0 && (!r || !contains(r,p))) {
        const key = [...keys].reverse().find(k => fields[k].rectangle && (!$("hideOthers").checked || k === selected) &&
          contains(fields[k].rectangle,p));
        if (key) { selected = key; r = fields[key].rectangle; }
      }
      const kind = !forceDraw && handle >= 0 ? "resize" : !forceDraw && r && contains(r,p) ? "move" : "draw";
      gesture = {kind,start:p,before,box:r ? {...r} : null,key:selected,handle};
    }
    if (e.isTrusted) canvas.setPointerCapture(e.pointerId);
    paint();
  });
  canvas.addEventListener("pointermove",e => {
    if (!gesture) return;
    if (gesture.kind === "pan") {
      stage.scrollLeft = gesture.scroll[0]-(e.clientX-gesture.client[0]);
      stage.scrollTop = gesture.scroll[1]-(e.clientY-gesture.client[1]); return;
    }
    const p = point(e), g = gesture, b = g.box; let r;
    if (g.kind === "draw") {
      if (p.x === g.start.x || p.y === g.start.y) return;
      r = {x:Math.min(p.x,g.start.x),y:Math.min(p.y,g.start.y),width:Math.abs(p.x-g.start.x),height:Math.abs(p.y-g.start.y)};
    } else if (g.kind === "move") {
      r = {...b,x:Math.max(0,Math.min(image.width-b.width,b.x+p.x-g.start.x)),
        y:Math.max(0,Math.min(image.height-b.height,b.y+p.y-g.start.y))};
    } else {
      let left = b.x, right = b.x+b.width, top = b.y, bottom = b.y+b.height;
      if ([0,6,7].includes(g.handle)) left = Math.min(p.x,right-1);
      if ([2,3,4].includes(g.handle)) right = Math.max(p.x,left+1);
      if ([0,1,2].includes(g.handle)) top = Math.min(p.y,bottom-1);
      if ([4,5,6].includes(g.handle)) bottom = Math.max(p.y,top+1);
      r = {x:left,y:top,width:right-left,height:bottom-top};
    }
    fields[g.key] = {...fields[g.key],status:"defined",rectangle:r}; g.updated = true; paint();
  });
  function release(e) {
    if (!gesture) return;
    // A click without movement must select, not create/resize a rectangle.
    if (gesture.kind !== "pan" && (point(e).x !== gesture.start.x || point(e).y !== gesture.start.y)) {
      canvas.dispatchEvent(new PointerEvent("pointermove",{clientX:e.clientX,clientY:e.clientY,pointerId:e.pointerId}));
    }
    const g = gesture; gesture = null;
    if (g.kind !== "pan") {
      if (g.kind === "draw" && g.updated) nextUndefined();
      remember(g.before); forceDraw = false; paint();
    }
    if (canvas.hasPointerCapture(e.pointerId)) canvas.releasePointerCapture(e.pointerId);
  }
  canvas.addEventListener("pointerup",release);
  window.addEventListener("pointerup",release);
  canvas.addEventListener("pointercancel",cancelGesture);
  canvas.addEventListener("lostpointercapture",cancelGesture);
  $("undo").onclick = () => { if (!gesture && undo.length) { redo.push(snapshot()); restore(undo.pop()); dirty = true; } };
  $("redo").onclick = () => { if (!gesture && redo.length) { undo.push(snapshot()); restore(redo.pop()); dirty = true; } };
  function clearField(absent) {
    if (!image || gesture) return;
    const before = snapshot();
    fields[selected] = {status:absent ? "not_present" : "undefined",readingOrientationDegreesCCW:fields[selected].readingOrientationDegreesCCW};
    if (absent) nextUndefined(); remember(before); paint();
  }
  $("remove").onclick = () => clearField(false);
  $("absent").onclick = () => clearField(true);
  $("redraw").onclick = () => { forceDraw = true; tell("کادر جدید این فیلد را بکشید؛ کادر قبلی پس از رسم جایگزین می‌شود."); };
  $("reading").onchange = () => {
    if (gesture) return;
    const before = snapshot(); fields[selected].readingOrientationDegreesCCW = Number($("reading").value); remember(before); paint();
  };
  $("approve").onchange = () => { const before = snapshot(); approved = $("approve").checked; remember(before); paint(); };
  $("hideOthers").onchange = paint;
  $("zoomIn").onclick = () => setZoom(scale*1.25);
  $("zoomOut").onclick = () => setZoom(scale/1.25);
  $("fit").onclick = fit;
  const observer = new ResizeObserver(() => { if (autoFit && !gesture) fit(); }); observer.observe(stage);
  window.addEventListener("keydown",e => {
    if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
      e.preventDefault(); $(e.shiftKey ? "redo" : "undo").click();
    } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") {e.preventDefault();$("redo").click();}
    else if (e.key === "Delete") { e.preventDefault(); $("remove").click(); }
    else if (e.key === "Escape") cancelGesture();
  });
  function exportAnnotation() {
    return {schemaVersion:"rectangular-card-rois/1",templateId:session.templateId,templateVersion:session.templateVersion,
      cardSide:"back",coordinateFrame:"normalized_image_pixel_edges",canonicalImage:clone(session.canonicalImage),
      normalization:clone(session.normalization),sourceProvenance:clone(session.sourceProvenance),
      referenceApproval:approved ? "owner_approved_for_annotation" : "pending_owner_visual_approval",
      annotationCompletionStatus:progress() === keys.length ? "complete" : "in_progress",fields:clone(fields)};
  }
  function importAnnotation(data, initial = false) {
    if (gesture) throw Error("ابتدا رسم را تمام کنید.");
    if (data.schemaVersion !== "rectangular-card-rois/1" || data.cardSide !== "back" ||
      data.coordinateFrame !== "normalized_image_pixel_edges" || data.templateId !== session.templateId ||
      data.templateVersion !== session.templateVersion || JSON.stringify(data.canonicalImage) !== JSON.stringify(session.canonicalImage) ||
      JSON.stringify(data.normalization) !== JSON.stringify(session.normalization) ||
      JSON.stringify(data.sourceProvenance) !== JSON.stringify(session.sourceProvenance)) throw Error("این فایل مربوط به تصویر یا نسخه مرجع دیگری است.");
    if (!data.fields || Object.keys(data.fields).sort().join() !== [...keys].sort().join()) throw Error("فهرست فیلدها نامعتبر است.");
    const cleaned = blank();
    for (const k of keys) {
      const f = data.fields[k];
      if (!f || !["undefined","defined","not_present"].includes(f.status) ||
        ![0,90,180,270].includes(f.readingOrientationDegreesCCW)) throw Error("وضعیت یا جهت فیلد نامعتبر است.");
      const r = f.rectangle;
      if (f.status === "defined") {
        if (!r || Object.keys(r).sort().join() !== "height,width,x,y" || !Object.values(r).every(Number.isInteger) ||
          r.x < 0 || r.y < 0 || r.width < 1 || r.height < 1 ||
          r.x+r.width > image.width || r.y+r.height > image.height) throw Error("مستطیل خارج از تصویر یا نامعتبر است.");
        cleaned[k] = {status:f.status,readingOrientationDegreesCCW:f.readingOrientationDegreesCCW,rectangle:{...r}};
      } else {
        if (r !== undefined) throw Error("فیلد تعریف‌نشده نباید کادر داشته باشد.");
        cleaned[k] = {status:f.status,readingOrientationDegreesCCW:f.readingOrientationDegreesCCW};
      }
    }
    const before = snapshot(); fields = cleaned;
    approved = initial && data.referenceApproval === "owner_approved_for_annotation";
    if (!initial) remember(before);
    selected = keys.find(k => fields[k].status === "undefined") || keys[0]; forceDraw = false; paint();
  }
  $("importButton").onclick = () => $("importFile").click();
  $("importFile").onchange = async () => {
    try { const file = $("importFile").files[0]; if (!file) return;
      if (file.size > 200000) throw Error("فایل JSON بیش از حد بزرگ است.");
      importAnnotation(JSON.parse(await file.text())); tell("کادرها باز شدند؛ مرجع را دوباره بررسی کنید.");
    } catch (e) { tell(e.message); } finally { $("importFile").value = ""; }
  };
  $("save").onclick = async () => {
    if (!image || saving || gesture) return;
    saving = true; paint();
    try {
      const result = await fetch("save",{method:"POST",headers:{"Content-Type":"application/json","X-Annotation-Token":session.saveToken},
        body:JSON.stringify(exportAnnotation())});
      const body = await result.json(); if (!result.ok) throw Error(body.error || "ذخیره ناموفق بود.");
      dirty = false; $("savePath").textContent = body.annotationPath;
      const bytes = new Blob([JSON.stringify(body.annotation,null,2)],{type:"application/json"});
      const href = URL.createObjectURL(bytes), a = document.createElement("a");
      a.href = href; a.download = body.filename; a.click(); setTimeout(() => URL.revokeObjectURL(href),30000);
      tell(progress() === keys.length ? "ذخیره شد. همه فیلدها تعیین شده‌اند." : "پیش‌نویس ذخیره شد؛ فیلدهای تعیین‌نشده باقی مانده‌اند.");
    } catch (e) { tell("ذخیره نشد: "+e.message); } finally { saving = false; paint(); }
  };
  window.addEventListener("beforeunload",e => { if (dirty) {e.preventDefault();e.returnValue="";} });
  // Read-only public inspection and normal UI entry points support local browser regression checks.
  globalThis.rectangularROI = {
    state:() => ({...snapshot(),scale,dirty,ready:!!image,gesture:gesture?.kind || null}),
    exportAnnotation,importAnnotation,selectField:choose,
    referencePixels:r => { const c = document.createElement("canvas"); c.width = r.width;c.height = r.height;
      c.getContext("2d").drawImage(image,r.x,r.y,r.width,r.height,0,0,r.width,r.height);
      return [...c.getContext("2d").getImageData(0,0,r.width,r.height).data]; }
  };
  (async () => {
    try {
      const response = await fetch("session.json",{cache:"no-store"});
      if (!response.ok) throw Error("نشست محلی در دسترس نیست؛ از فرمان راه‌اندازی استفاده کنید.");
      session = await response.json(); fields = blank();
      const reference = await fetch("reference.png",{cache:"no-store"});
      if (!reference.ok) throw Error("تصویر مرجع بارگذاری نشد.");
      const bytes = await reference.arrayBuffer();
      const hash = [...new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))].map(x => x.toString(16).padStart(2,"0")).join("");
      if (hash !== session.canonicalImage.sha256) throw Error("اثر انگشت تصویر با نشست برابر نیست.");
      image = await createImageBitmap(new Blob([bytes],{type:"image/png"}));
      if (image.width !== session.canonicalImage.width || image.height !== session.canonicalImage.height) throw Error("ابعاد مرجع نامعتبر است.");
      canvas.width = image.width; canvas.height = image.height;
      const saved = await fetch("saved.json",{cache:"no-store"});
      if (saved.ok) { const data = await saved.json(); if (data) importAnnotation(data,true); }
      fit(); dirty = false; paint();
      tell("تصویر آماده است. مرجع را بررسی کنید و مستطیل فیلدها را با کشیدن ماوس رسم کنید.");
    } catch (e) { image = null; tell(e.message); $("save").disabled = true; }
  })();
})();
