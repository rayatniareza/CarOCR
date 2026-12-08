// Execute only on /test/ with the synthetic session, in an actual browser.
globalThis.rectangleChecks = (async () => {
  const app = globalThis.rectangularROI, $ = id => document.getElementById(id);
  const checks = [], equal = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  function check(name, value) { if (!value) throw Error("FAIL: "+name); checks.push(name); }
  check("synthetic session only",app.exportAnnotation().templateId === "synthetic-rectangle-ui-test");
  check("preloaded image ready without file selection",app.state().ready && $("surface").width === 1600 && $("surface").height === 1000);
  const original = app.exportAnnotation();
  check("initial fields have no assigned coordinates",Object.values(original.fields).every(f => !f.rectangle && f.status === "undefined"));
  const surface = $("surface"), stage = $("stage");
  function pointer(type,x,y,extra={}) {
    const r = surface.getBoundingClientRect();
    surface.dispatchEvent(new PointerEvent(type,{bubbles:true,pointerId:999,button:0,buttons:type === "pointerup" ? 0 : 1,
      clientX:r.left+x*r.width/surface.width,clientY:r.top+y*r.height/surface.height,...extra}));
  }
  function drag(from,to) { pointer("pointerdown",...from);pointer("pointermove",...to);pointer("pointerup",...to); }
  function select(key) { document.querySelector(`[data-field="${key}"]`).click(); }
  function redraw(key,from=[300,300],to=[700,550]) {select(key);$("redraw").click();drag(from,to);}
  function rectangle(key="usage") { return app.state().fields[key].rectangle; }
  const directions = [[[300,300],[700,550]],[[700,550],[300,300]],[[700,300],[300,550]],[[300,550],[700,300]]];
  for (let i=0;i<directions.length;i++) {
    const [from,to] = directions[i]; select("usage");$("redraw").click();
    pointer("pointerdown",...from);pointer("pointermove",...to);
    check("continuous drag preview direction "+i,equal(rectangle(),{x:300,y:300,width:400,height:250}) && app.state().gesture === "draw");
    pointer("pointerup",...to);
    check("draw completed direction "+i,equal(rectangle(),{x:300,y:300,width:400,height:250}));
  }
  check("automatic next undefined field",app.state().selected === "system");
  pointer("pointerdown",1000,800,{button:2,buttons:2});pointer("pointerup",1100,900,{button:2});
  check("right button does not draw",app.state().fields.system.status === "undefined");
  pointer("pointerdown",1000,800);pointer("pointerup",1000,800);
  check("click does not create zero rectangle",app.state().fields.system.status === "undefined");
  pointer("pointerdown",500,400);pointer("pointerup",500,400);
  check("click rectangle selects it",app.state().selected === "usage");
  drag([500,400],[540,430]);
  check("interior drag moves without resizing",equal(rectangle(),{x:340,y:330,width:400,height:250}));
  $("undo").click();check("undo move",equal(rectangle(),{x:300,y:300,width:400,height:250}));
  $("redo").click();check("redo move",equal(rectangle(),{x:340,y:330,width:400,height:250}));
  // Eight handles, each tested from the same large synthetic rectangle.
  const handles = [[300,300],[500,300],[700,300],[700,425],[700,550],[500,550],[300,550],[300,425]];
  const expected = [
    {x:320,y:315,width:380,height:235},{x:300,y:315,width:400,height:235},
    {x:300,y:315,width:420,height:235},{x:300,y:300,width:420,height:250},
    {x:300,y:300,width:420,height:265},{x:300,y:300,width:400,height:265},
    {x:320,y:300,width:380,height:265},{x:320,y:300,width:380,height:250}
  ];
  for (let i=0;i<8;i++) {
    redraw("usage");select("usage");
    drag(handles[i],[handles[i][0]+20,handles[i][1]+15]);
    check("rectangular resize handle "+i,equal(rectangle(),expected[i]));
  }
  redraw("usage");select("usage");drag([700,425],[1800,425]);
  check("resize remains within image",rectangle().x+rectangle().width === 1600);
  redraw("usage");select("usage");drag([300,425],[710,425]);
  check("crossing edge prevents zero width",rectangle().width === 1);
  redraw("usage");select("usage");drag([500,425],[-500,-500]);
  check("movement clamped to image bounds",rectangle().x === 0 && rectangle().y === 0 && rectangle().width === 400);
  redraw("usage");select("usage");
  const beforeZoom = cloneFields();
  function cloneFields() {return JSON.parse(JSON.stringify(app.state().fields));}
  $("zoomIn").click();$("zoomOut").click();$("fit").click();
  check("zoom and fit retain exact coordinates",equal(cloneFields(),beforeZoom));
  // Browser layout and display scaling go through actual getBoundingClientRect().
  stage.style.width = "420px"; window.dispatchEvent(new Event("resize"));
  await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  document.body.style.zoom = "1.25";
  $("zoomIn").click();stage.scrollLeft=80;stage.scrollTop=25;
  check("resized layout display scaling and pan retain coordinates",equal(cloneFields(),beforeZoom));
  redraw("system",[900,600],[1100,650]);
  check("drawing after zoom pan and scaling maps source pixels",equal(rectangle("system"),{x:900,y:600,width:200,height:50}));
  document.body.style.zoom="";stage.style.width="";$("fit").click();
  select("usage");
  const box = rectangle();
  check("preview dimensions exactly match rectangle",$("crop").width === box.width && $("crop").height === box.height);
  const cropPixels = [...$("crop").getContext("2d").getImageData(0,0,box.width,box.height).data];
  check("preview exact source-pixel crop",equal(cropPixels,app.referencePixels(box)));
  $("reading").value="90";$("reading").dispatchEvent(new Event("change"));
  check("reading orientation independent of geometry",equal(rectangle(),box) && app.state().fields.usage.readingOrientationDegreesCCW === 90);
  check("vertical reading does not rotate preview geometry",$("crop").width === box.width && $("crop").height === box.height);
  $("remove").click();check("delete removes geometry",!rectangle() && app.state().fields.usage.status === "undefined");
  $("undo").click();check("undo deletion restores rectangle",equal(rectangle(),box));
  $("redo").click();check("redo deletion",!rectangle());
  redraw("serial_number",[1400,100],[1404,850]);
  check("narrow vertical rectangle allowed",equal(rectangle("serial_number"),{x:1400,y:100,width:4,height:750}));
  select("color");$("absent").click();
  check("not present is distinct from incomplete",app.state().fields.color.status === "not_present" && !app.state().fields.color.rectangle);
  $("undo").click();check("undo absent status",app.state().fields.color.status === "undefined");
  $("redo").click();
  $("hideOthers").checked=true;$("hideOthers").dispatchEvent(new Event("change"));
  check("hide others retains stored fields",!!rectangle("serial_number"));
  $("hideOthers").checked=false;
  const exported=app.exportAnnotation(), geometry=cloneFields();
  app.importAnnotation(JSON.parse(JSON.stringify(exported)));
  check("JSON round trip retains rectangles and reading orientation",equal(cloneFields(),geometry));
  for (const kind of ["wrongHash","zeroWidth","outside","polygon"]) {
    const invalid=JSON.parse(JSON.stringify(exported));
    if(kind==="wrongHash") invalid.canonicalImage.sha256="wrong";
    else {
      invalid.fields.usage={status:"defined",readingOrientationDegreesCCW:0,
        rectangle:kind==="polygon" ? {points:[[0,0],[1,1]]} : {x:kind==="outside"?1600:0,y:0,width:kind==="zeroWidth"?0:2,height:10}};
    }
    let refused=false;try{app.importAnnotation(invalid);}catch{refused=true;}
    check("invalid import refused: "+kind,refused && equal(cloneFields(),geometry));
  }
  const dt=new DataTransfer();dt.items.add(new File([JSON.stringify(exported)],"synthetic-annotation.json",{type:"application/json"}));
  $("importFile").files=dt.files;await $("importFile").onchange();
  check("file-input JSON reimport",equal(cloneFields(),geometry));
  const noToken=await fetch("save",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(exported)});
  check("save without authorization refused",noToken.status===403);
  $("save").click();
  for (let i=0;i<150 && !$("savePath").textContent;i++) await new Promise(resolve=>setTimeout(resolve,20));
  check("save button persists JSON to private test folder",$("savePath").textContent.includes("browser-test") && $("savePath").textContent.endsWith(".json"));
  const saved=await (await fetch("saved.json",{cache:"no-store"})).json();
  check("saved JSON exactly matches exported field geometry",equal(saved.fields,geometry) && saved.schemaVersion==="rectangular-card-rois/1");
  check("save clears unsaved state",!app.state().dirty);
  return {status:"passed",assertions:checks.length,checks,scope:"actual_Chromium_synthetic_session_only",
    realOwnerFieldsAssigned:false};
})();
