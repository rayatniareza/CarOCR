// Actual Chromium check harness; use ONLY a synthetic CLI normalized.png.
window.normalizedRoiChecks = (async () => {
  const checks=[];
  function check(name,condition){if(!condition)throw Error("FAIL: "+name);checks.push(name);}
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  check("normalized PNG loaded in ROI-only mode",!!bitmap&&$("normalized").checked&&inPlane);
  check("no manual corner requirement",corners.length===0);
  check("no duplicate normalization or resampling",base===bitmap&&planeSettings.angle===0);
  check("legacy geometry controls hidden and disabled",$("manualGeometry").hidden&&
    ["width","height","angle","corner","setCorner","rectify","source","reset"].every(id=>$(id).disabled));
  const dims=[bitmap.width,bitmap.height],originalHash=digest,sourceFile=$("file").files[0];
  const reference=document.createElement("canvas");reference.width=bitmap.width;reference.height=bitmap.height;
  const rc=reference.getContext("2d");rc.drawImage(bitmap,0,0);
  check("preview pixels unchanged from normalized input",same([...rc.getImageData(7,11,5,5).data],[...ctx.getImageData(7,11,5,5).data]));
  const capture=canvas.setPointerCapture;
  canvas.setPointerCapture=()=>{};
  try{
    $("field").value="usage";$("kind").value="region";$("mode").value="draw";$("zoom").value=75;zoom();show();
    function pointer(type,x,y){
      const r=canvas.getBoundingClientRect();
      canvas.dispatchEvent(new PointerEvent(type,{bubbles:true,pointerId:999,
        clientX:r.left+x*r.width/canvas.width,clientY:r.top+y*r.height/canvas.height}));
    }
    pointer("pointerdown",dims[0]*.2,dims[1]*.2);
    pointer("pointermove",dims[0]*.6,dims[1]*.3);pointer("pointerup",dims[0]*.6,dims[1]*.3);
    check("normalized ROI coordinates follow input dimensions",fields.usage.region.every((v,i)=>Math.abs(v-[.2,.2,.6,.3][i])<1e-8));
    $("verified").checked=true;
    const saved=annotation();
    check("normalized coordinate export schema",saved.schemaVersion==="normalized-card-rois/1"&&
      saved.coordinateFrame==="normalized_card_pixel_edges"&&same(saved.imageSize,dims));
    check("export contains no manual geometry",!["corners","planeSize","orientationDegreesCCW"].some(k=>k in saved));
    check("export binds normalized PNG hash",saved.sourceSha256===originalHash);
    previews();
    check("normalized image ROI crop preview and contact sheet",$("contact").querySelectorAll("figure").length===4);
    check("crop pixel dimensions match coordinate edges",crop(base,fields.usage.region).width===
      pixelEdges(fields.usage.region,dims)[2]-pixelEdges(fields.usage.region,dims)[0]);
    await importAnnotation(new File([JSON.stringify(saved)],"normalized-card-rois.json"));
    check("ROI-only import does not warp",base===bitmap&&same([base.width,base.height],dims)&&same(fields.usage.region,saved.fields.usage.region));
    check("import clears owner verification",!$("verified").checked);
    let refused=false;try{rectify();}catch{refused=true;}
    check("second geometry correction refused",refused&&same([base.width,base.height],dims));
    refused=false;try{await importAnnotation(new File([JSON.stringify({...saved,imageSize:[1,1]})],"bad.json"));}catch{refused=true;}
    check("wrong normalized dimensions refused",refused);
    refused=false;try{await importAnnotation(new File([JSON.stringify({...saved,schemaVersion:"manual-card-geometry/1"})],"legacy.json"));}catch{refused=true;}
    check("manual geometry schema not silently reinterpreted",refused);
    const dt=new DataTransfer();dt.items.add(new File(["raw"],"raw.jpg",{type:"image/jpeg"}));$("file").files=dt.files;
    await $("file").onchange();
    check("raw JPEG refused in normalized mode without stale export",!bitmap&&!digest&&!inPlane);
    const restore=new DataTransfer();restore.items.add(sourceFile);$("file").files=restore.files;await $("file").onchange();
    check("new normalized load still needs no geometry",inPlane&&base===bitmap&&corners.length===0);
    await importAnnotation(new File([JSON.stringify(saved)],"normalized-card-rois.json"));
    return {status:"passed",assertions:checks.length,checks,fixtureScope:"synthetic_CLI_output_only",
      normalizedDimensions:dims,rawImagesUploadedToExternalServices:false};
  }finally{canvas.setPointerCapture=capture;}
})()
