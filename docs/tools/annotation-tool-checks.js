// Run in the real Chromium annotation page after loading ONLY the synthetic
// tests/fixtures/geometry_audit/back-perspective.png. Returns non-sensitive results.
// Pointer events are DOM-dispatched; pointer capture alone is shimmed because
// Chromium refuses capture for untrusted synthetic pointer IDs. Native file
// chooser uploads/control clicks/downloads are separately exercised by browser tools.
window.annotationChecks = (async () => {
  const checks=[];
  function check(name,condition){if(!condition)throw Error("FAIL: "+name);checks.push(name);}
  const near=(a,b,t=1e-8)=>Math.abs(a-b)<t;
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  check("synthetic image loaded",!!bitmap&&bitmap.width===2200&&bitmap.height===1700);
  $("normalized").checked=false;$("normalized").dispatchEvent(new Event("change"));
  document.querySelectorAll(".test-hit").forEach(e=>e.remove());
  function pointer(type,x,y,extra={}){
    const r=canvas.getBoundingClientRect();
    canvas.dispatchEvent(new PointerEvent(type,{bubbles:true,pointerId:999,
      clientX:r.left+x*r.width/canvas.width,clientY:r.top+y*r.height/canvas.height,...extra}));
  }
  const capture=canvas.setPointerCapture;
  canvas.setPointerCapture=()=>{};
  try{
    corners=[];fields={};setSource();$("zoom").value=25;zoom();show();
    const truth=[[240,180],[1800,130],[1880,1500],[150,1430]];
    for(const p of truth){pointer("pointerdown",...p);pointer("pointerup",...p);}
    check("four corner selection at 25% CSS scale",corners.every((p,i)=>p.every((v,j)=>near(v,truth[i][j]))));
    pointer("pointerdown",240,180);pointer("pointermove",250,190);pointer("pointerup",250,190);
    check("corner handle movement",near(corners[0][0],250)&&near(corners[0][1],190));
    $("corner").value="0";sync();$("cx").value=240;$("cy").value=180;$("setCorner").click();
    check("numeric corner adjustment",near(corners[0][0],240)&&near(corners[0][1],180));
    $("width").value=800;$("height").value=600;$("angle").value=0;$("rectify").click();
    check("perspective and canonical preview dimensions",inPlane&&base.width===800&&base.height===600&&perspective.width===800);
    const H=solve([[0,0],[800,0],[800,600],[0,600]],corners);
    check("homography maps destination edges to source corners",[[0,0],[800,0],[800,600],[0,600]].every(([x,y],i)=>{
      const z=H[6]*x+H[7]*y+1;return near((H[0]*x+H[1]*y+H[2])/z,truth[i][0])&&near((H[3]*x+H[4]*y+H[5])/z,truth[i][1]);}));
    check("crop pixel rounding matches Python ties-to-even",equal(pixelEdges([.5/800,1.5/600,2.5/800,3.5/600],[800,600]),[0,2,2,4]));
    check("subpixel empty regions refused",!validPixelRegion([.001,.001,.00101,.00101],[800,600]));
    $("field").value="usage";$("kind").value="region";$("mode").value="draw";
    $("zoom").value=150;zoom();show();
    pointer("pointerdown",80,120);pointer("pointermove",320,240);pointer("pointerup",320,240);
    check("value ROI drawing at 150% zoom",fields.usage.region.every((v,i)=>near(v,[.1,.2,.4,.4][i])));
    $("mode").value="edit";pointer("pointerdown",200,180);pointer("pointermove",240,210);pointer("pointerup",240,210);
    check("ROI movement",fields.usage.region.every((v,i)=>near(v,[.15,.25,.45,.45][i])));
    pointer("pointerdown",360,270);pointer("pointermove",400,300);pointer("pointerup",400,300);
    check("ROI corner resizing",fields.usage.region.every((v,i)=>near(v,[.15,.25,.5,.5][i])));
    const before=clone(fields),rectBefore=canvas.getBoundingClientRect();
    canvas.style.width="437px";canvas.style.height="327.75px";
    const p=point({clientX:canvas.getBoundingClientRect().left+437*.37,clientY:canvas.getBoundingClientRect().top+327.75*.61});
    check("coordinate accuracy after arbitrary CSS resize",near(p[0],800*.37)&&near(p[1],600*.61));
    zoom();
    viewport.scrollLeft=0;viewport.scrollTop=0;$("mode").value="pan";
    pointer("pointerdown",400,300);pointer("pointermove",200,100);pointer("pointerup",200,100);
    check("pan changes scroll without changing ROIs",(viewport.scrollLeft>0||viewport.scrollTop>0)&&equal(fields,before));
    const r=canvas.getBoundingClientRect(),mapped=point({clientX:r.left+r.width*.5,clientY:r.top+r.height*.5});
    check("coordinate accuracy after scroll",near(mapped[0],400)&&near(mapped[1],300));
    $("kind").value="labelRegion";$("mode").value="draw";$("zoom").value=50;zoom();show();
    pointer("pointerdown",450,150);pointer("pointermove",650,240);pointer("pointerup",650,240);
    check("separate label ROI",validRegion(fields.usage.labelRegion)&&!equal(fields.usage.region,fields.usage.labelRegion));
    $("landmark").checked=true;$("landmark").dispatchEvent(new Event("change"));
    check("explicit printed-label landmark selection",fields.usage.registrationLandmark===true);
    $("field").value="model_year";$("field").dispatchEvent(new Event("change"));
    check("field selection selects field-specific profile",$("profile").value==="digits");
    ["x0","y0","x1","y1"].forEach((id,i)=>{$(id).value=[.2,.6,.4,.7][i];});
    $("kind").value="region";$("setBox").click();
    check("annotation numeric editing",equal(fields.model_year.region,[.2,.6,.4,.7]));
    $("template").value="synthetic-annotation-ui-v1";
    $("verified").checked=true;
    const exported=annotation(),def=templateDefinition();
    check("versioned export with correct source hash and orientation",exported.sourceSha256===digest&&exported.orientationDegreesCCW===0&&exported.templateVersion==="1");
    check("template export contains dimensions ratio landmarks profiles",equal(def.canonical.size,[800,600])&&near(def.canonical.aspectRatio,4/3)&&def.registration.landmarks.length===1&&def.fields.model_year.profile==="digits");
    check("template draft excludes source hash and field values",!JSON.stringify(def).includes(digest)&&!JSON.stringify(def).includes("groundTruth")&&!JSON.stringify(def).includes("sourceFilename")&&def.automaticRegistrationEnabled===false);
    fields={};await importAnnotation(new File([JSON.stringify(exported)],"synthetic.json",{type:"application/json"}));
    check("JSON import roundtrip retains regions",equal(fields.usage.region,exported.fields.usage.region)&&equal(fields.model_year.region,exported.fields.model_year.region));
    check("import always clears verification",!$("verified").checked);
    let unverifiedRefused=false;try{annotation();}catch{unverifiedRefused=true;}
    check("unverified re-export refused",unverifiedRefused);
    let refused=false;try{await importAnnotation(new File([JSON.stringify({...exported,sourceSha256:"wrong"})],"wrong.json"));}catch{refused=true;}
    check("mismatched source import rejected",refused);
    refused=false;try{await importAnnotation(new File([JSON.stringify({...exported,fields:{usage:{region:[0,0,2,1],profile:"text"}}})],"bad.json"));}catch{refused=true;}
    check("out-of-range imported ROI rejected",refused);
    $("verified").checked=true;$("visuals").click();
    check("approval stages crops and contact sheet generated",$("contact").querySelectorAll("figure").length===9);
    check("preview PNG links are local data URLs",[...$("contact").querySelectorAll("a")].every(a=>a.href.startsWith("data:image/png;")));
    const saved=clone(exported);
    for(const a of [90,180,270]){
      $("angle").value=a;$("angle").dispatchEvent(new Event("change"));$("rectify").click();
      check("rotation "+a+" dimensions",inPlane&&base.width===(a%180?600:800)&&base.height===(a%180?800:600));
      check("rotation "+a+" invalidates old regions",Object.keys(fields).length===0&&!$("verified").checked);
      const test=base.getContext("2d").getImageData(0,0,1,1).data;
      const sourcePoints={90:[799,0],180:[799,599],270:[0,599]};
      const q=sourcePoints[a],orig=perspective.getContext("2d").getImageData(...q,1,1).data;
      check("rotation "+a+" preview pixels match",equal([...test],[...orig]));
      $("field").value="usage";$("kind").value="region";$("mode").value="draw";
      pointer("pointerdown",base.width*.2,base.height*.3);
      pointer("pointermove",base.width*.6,base.height*.5);pointer("pointerup",base.width*.6,base.height*.5);
      check("rotation "+a+" ROI normalized coordinates",fields.usage.region.every((v,i)=>near(v,[.2,.3,.6,.5][i])));
    }
    const sourceFile=$("file").files[0];
    async function loadFile(file){
      const transfer=new DataTransfer();transfer.items.add(file);$("file").files=transfer.files;
      await $("file").onchange();
    }
    const smaller=document.createElement("canvas");smaller.width=1100;smaller.height=850;
    smaller.getContext("2d").drawImage(bitmap,0,0,1100,850);
    const blob=await new Promise(ok=>smaller.toBlob(ok,"image/png"));
    await loadFile(new File([blob],"synthetic-half-resolution.png",{type:"image/png"}));
    check("different resolution image decoding",bitmap.width===1100&&bitmap.height===850);
    check("new source clears stale annotation",!inPlane&&Object.keys(fields).length===0&&corners.length===0&&!$("verified").checked);
    corners=truth.map(p=>p.map(v=>v/2));$("width").value=800;$("height").value=600;$("angle").value=0;
    $("rectify").click();
    check("half-resolution canonical rectification",inPlane&&base.width===800&&base.height===600);
    await loadFile(new File(["not an image"],"invalid.png",{type:"image/png"}));
    check("failed decode cannot export previous source",!bitmap&&!digest&&!inPlane&&Object.keys(fields).length===0);
    await loadFile(sourceFile);
    // Restore a reviewable synthetic state for native export/download testing.
    await importAnnotation(new File([JSON.stringify(saved)],"synthetic.json"));
    $("verified").checked=true;
    return {status:"passed",checks,assertions:checks.length,
      pointerMethod:"DOM PointerEvents with capture-only shim; native controls/uploads/downloads tested separately",
      syntheticAnnotation:annotation(),syntheticTemplate:templateDefinition()};
  }finally{canvas.setPointerCapture=capture;}
})()
