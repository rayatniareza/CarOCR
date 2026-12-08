"use strict";
// No network, persistence, OCR, or inferred regions. Coordinates use pixel edges.
const $ = id => document.getElementById(id);
const canvas = $("canvas"), ctx = canvas.getContext("2d"), viewport = $("viewport");
const labels = {usage:"کاربری",system:"سیستم",type:"تیپ",model_year:"مدل",capacity:"ظرفیت",
  fuel_type:"نوع سوخت",color:"رنگ",engine_number:"شماره موتور",chassis_number:"شماره شاسی",
  body_number:"شماره بدنه",serial_number:"شماره سریال",owner_name:"نام مالک",
  national_id:"کد ملی",vin:"VIN",plate:"پلاک"};
const fieldsBySide = {back:Object.keys(labels).slice(0,11),front:["owner_name","national_id","vin","plate"]};
const defaultProfile = key => ["model_year","capacity","national_id"].includes(key) ? "digits" :
  ["engine_number","chassis_number","body_number","serial_number","vin"].includes(key) ? "latin" : key==="plate" ? "plate" : "text";
let bitmap=null, base=null, corners=[], fields={}, inPlane=false, digest=null, planeSettings=null;
let perspective=null, drag=null, revision=0, loading=0;
const clone = x => JSON.parse(JSON.stringify(x));
function status(text){$("status").textContent=text;}
function guard(action){return (...args)=>{try{return action(...args);}catch(e){status(e.message);}};}
function changed(){revision++;$("verified").checked=false;$("contact").replaceChildren();show();}
function populate(){
  $("field").replaceChildren(...fieldsBySide[$("side").value].map(k=>new Option(`${k} (${labels[k]})`,k)));
  sync();
}
function sync(){
  const key=$("field").value, f=fields[key], box=f?.[$("kind").value];
  $("profile").value=f?.profile||defaultProfile(key);
  ["x0","y0","x1","y1"].forEach((id,i)=>{$(id).value=box?box[i]:"";});
  $("landmark").checked=!!f?.registrationLandmark;
  $("landmarkText").value=labels[key]||"";
  const p=corners[+$("corner").value];
  $("cx").value=p?p[0]:"";$("cy").value=p?p[1]:"";
}
function zoom(){
  const scale=+$("zoom").value/100;
  canvas.style.width=canvas.width*scale+"px";canvas.style.height=canvas.height*scale+"px";
  $("zoomValue").value=$("zoom").value+"%";
}
function fit(){
  if(!base)return;
  $("zoom").value=Math.max(10,Math.min(300,Math.floor(100*(viewport.clientWidth-20)/base.width)));
  zoom();viewport.scrollLeft=viewport.scrollTop=0;
}
function handles(box,color){
  const r=6/(+$("zoom").value/100);
  ctx.fillStyle=color;
  for(const [x,y] of [[box[0],box[1]],[box[2],box[1]],[box[2],box[3]],[box[0],box[3]]])
    ctx.fillRect(x-r,y-r,2*r,2*r);
}
function show(){
  if(!base){ctx.clearRect(0,0,canvas.width,canvas.height);return;}
  if(canvas.width!==base.width)canvas.width=base.width;
  if(canvas.height!==base.height)canvas.height=base.height;
  ctx.clearRect(0,0,canvas.width,canvas.height);ctx.drawImage(base,0,0);
  ctx.lineWidth=2/(+$("zoom").value/100);ctx.font=`${14/(+$("zoom").value/100)}px Arial`;
  if(!inPlane){
    if(corners.length){ctx.strokeStyle="red";ctx.beginPath();corners.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));if(corners.length===4)ctx.closePath();ctx.stroke();}
    corners.forEach((p,i)=>{handles([...p,...p],"red");ctx.fillText(String(i+1),p[0]+10,p[1]+15);});
  }else for(const [key,f] of Object.entries(fields))for(const kind of ["region","labelRegion"]){
    if(!f[kind])continue;const box=pixelEdges(f[kind],[canvas.width,canvas.height]);
    ctx.strokeStyle=kind==="region"?"#008000":"#0044dd";ctx.strokeRect(box[0],box[1],box[2]-box[0],box[3]-box[1]);
    ctx.fillStyle=ctx.strokeStyle;ctx.fillText(key+" "+kind,box[0],Math.max(14,box[1]-5));
    if(key===$("field").value&&kind===$("kind").value)handles(box,ctx.strokeStyle);
  }
  $("regions").textContent=JSON.stringify(fields,null,2);zoom();sync();
}
function point(e){
  const r=canvas.getBoundingClientRect();
  // Canvas has no border: CSS sizing, scrolling and zoom all enter this mapping.
  return [Math.max(0,Math.min(canvas.width,(e.clientX-r.left)*canvas.width/r.width)),
    Math.max(0,Math.min(canvas.height,(e.clientY-r.top)*canvas.height/r.height))];
}
function setSource(){base=bitmap;inPlane=false;drag=null;show();fit();}
function inputMode(){
  const normalized=$("normalized").checked;
  $("manualGeometry").hidden=normalized;
  for(const id of ["width","height","angle","corner","cx","cy","setCorner","rectify","source","reset"])$(id).disabled=normalized;
  fields={};corners=[];planeSettings=null;perspective=null;
  if(bitmap&&normalized){
    base=bitmap;inPlane=true;planeSettings={size:[bitmap.width,bitmap.height],angle:0};
    status("Normalized reference opened unchanged. Review it, then draw field ROIs; no geometric correction is required or permitted in this mode.");
  }else if(bitmap){setSource();status("Legacy raw-image manual geometry mode. Not the automatic normalization workflow.");}
  changed();fit();
}
$("normalized").onchange=inputMode;
function invalidateGeometry(){
  planeSettings=null;perspective=null;fields={};setSource();changed();
}
function validRegion(r){return Array.isArray(r)&&r.length===4&&r.every(Number.isFinite)&&0<=r[0]&&r[0]<r[2]&&r[2]<=1&&0<=r[1]&&r[1]<r[3]&&r[3]<=1;}
function pixelEdges(r,size){
  // Match Python round(), including .5 ties-to-even, for exact CLI crop boxes.
  return r.map((v,i)=>{const x=v*size[i%2],n=Math.floor(x);return x-n===.5?n+n%2:Math.round(x);});
}
function validPixelRegion(r,size){
  if(!validRegion(r))return false;
  const b=pixelEdges(r,size);return b[2]>b[0]&&b[3]>b[1];
}
function validateCorners(points){
  if(!bitmap||!Array.isArray(points)||points.length!==4)throw Error("Four visible physical corners are required.");
  for(const p of points)if(!Array.isArray(p)||p.length!==2||!p.every(Number.isFinite)||p[0]<0||p[1]<0||p[0]>bitmap.width||p[1]>bitmap.height)throw Error("Corner outside source image.");
  for(let i=0;i<4;i++){
    const a=points[i],b=points[(i+1)%4],c=points[(i+2)%4];
    if((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])<=1)throw Error("Corners must form a clockwise convex quad, starting at displayed top-left.");
  }
}
function solve(source,dest){
  const rows=[];for(let i=0;i<4;i++){const[x,y]=source[i],[u,v]=dest[i];rows.push([x,y,1,0,0,0,-u*x,-u*y,u],[0,0,0,x,y,1,-v*x,-v*y,v]);}
  for(let c=0;c<8;c++){let p=c;for(let r=c+1;r<8;r++)if(Math.abs(rows[r][c])>Math.abs(rows[p][c]))p=r;
    if(Math.abs(rows[p][c])<1e-9)throw Error("Degenerate corners");[rows[c],rows[p]]=[rows[p],rows[c]];
    const d=rows[c][c];rows[c]=rows[c].map(v=>v/d);
    for(let r=0;r<8;r++)if(r!==c){const s=rows[r][c];rows[r]=rows[r].map((v,j)=>v-s*rows[c][j]);}}
  return rows.map(r=>r[8]);
}
function rectify(preserve=false){
  if($("normalized").checked)throw Error("Normalized input must not receive a second geometric correction.");
  validateCorners(corners);
  const w=+$("width").value,h=+$("height").value,a=+$("angle").value;
  if(!Number.isInteger(w)||!Number.isInteger(h)||w<64||h<64||w>2400||h>2400||w*h>4000000||![0,90,180,270].includes(a))throw Error("Invalid plane dimensions or orientation.");
  const src=document.createElement("canvas");src.width=bitmap.width;src.height=bitmap.height;
  const sc=src.getContext("2d");sc.drawImage(bitmap,0,0);const data=sc.getImageData(0,0,src.width,src.height).data;
  const H=solve([[0,0],[w,0],[w,h],[0,h]],corners), plane=document.createElement("canvas");
  plane.width=w;plane.height=h;const pc=plane.getContext("2d"),out=pc.createImageData(w,h);
  // Destination center -> source edge coordinate -> nearest source pixel center.
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const px=x+.5,py=y+.5,z=H[6]*px+H[7]*py+1;
    const sx=Math.floor((H[0]*px+H[1]*py+H[2])/z),sy=Math.floor((H[3]*px+H[4]*py+H[5])/z);
    const i=(y*w+x)*4,j=(sy*src.width+sx)*4,inside=sx>=0&&sy>=0&&sx<src.width&&sy<src.height;
    for(let c=0;c<3;c++)out.data[i+c]=inside?data[j+c]:255;out.data[i+3]=255;
  }
  pc.putImageData(out,0,0);
  const oriented=document.createElement("canvas");oriented.width=a%180?h:w;oriented.height=a%180?w:h;
  const oc=oriented.getContext("2d");
  if(a===90){oc.translate(0,w);oc.rotate(-Math.PI/2);}
  if(a===180){oc.translate(w,h);oc.rotate(Math.PI);}
  if(a===270){oc.translate(h,0);oc.rotate(Math.PI/2);}oc.drawImage(plane,0,0);
  perspective=plane;base=oriented;inPlane=true;planeSettings={size:[w,h],angle:a};
  if(!preserve)fields={};
  changed();fit();status("Canonical preview: verify alignment, then draw actual value and optional label boxes.");
}
$("file").onchange=async()=>{
  const token=++loading,file=$("file").files[0];if(!file)return;
  // A failed/new load must not leave the previous source exportable.
  bitmap?.close();bitmap=base=null;digest=null;corners=[];fields={};planeSettings=null;perspective=null;inPlane=false;changed();
  try{
    if(file.size>5*1024*1024)throw Error("Image exceeds local 5 MiB limit.");
    if($("normalized").checked&&file.type!=="image/png")throw Error("ROI-only mode requires the CLI normalized PNG, not a raw JPEG. Normalize the raw image first.");
    const bytes=await file.arrayBuffer(),loaded=await createImageBitmap(file,{imageOrientation:"from-image"});
    if(token!==loading){loaded.close();return;}
    if(loaded.width*loaded.height>12000000){loaded.close();throw Error("Image exceeds local 12 MP limit.");}
    digest=[...new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))].map(x=>x.toString(16).padStart(2,"0")).join("");
    if(token!==loading){loaded.close();return;}bitmap=loaded;base=bitmap;
    $("width").value=Math.min(bitmap.width,2400);$("height").value=Math.min(bitmap.height,2400);inputMode();
  }catch(e){status("Image not loaded: "+e.message);}
};
canvas.onpointerdown=e=>{
  if(!base)return;
  e.preventDefault();
  const p=point(e);canvas.setPointerCapture(e.pointerId);
  if(e.altKey||$("mode").value==="pan"){drag={type:"pan",client:[e.clientX,e.clientY],scroll:[viewport.scrollLeft,viewport.scrollTop]};return;}
  if(!inPlane){
    const radius=12/(+$("zoom").value/100),index=corners.findIndex(q=>Math.hypot(q[0]-p[0],q[1]-p[1])<=radius);
    if(index>=0){drag={type:"corner",index};$("corner").value=index;}
    else if(corners.length<4){corners.push(p);$("corner").value=corners.length-1;changed();}
    return;
  }
  const key=$("field").value,kind=$("kind").value,box=fields[key]?.[kind];
  if($("mode").value==="edit"){
    if(!box){status("Draw the selected box before editing.");return;}
    const b=box.map((v,i)=>v*(i%2?canvas.height:canvas.width)),radius=12/(+$("zoom").value/100);
    const pts=[[b[0],b[1]],[b[2],b[1]],[b[2],b[3]],[b[0],b[3]]];
    const handle=pts.findIndex(q=>Math.hypot(q[0]-p[0],q[1]-p[1])<=radius);
    if(handle<0&&(p[0]<b[0]||p[0]>b[2]||p[1]<b[1]||p[1]>b[3]))return;
    drag={type:handle<0?"move":"resize",handle,key,kind,start:p,box:b};
  }else drag={type:"draw",key,kind,start:p};
};
canvas.onpointermove=e=>{
  if(!drag)return;
  if(drag.type==="pan"){viewport.scrollLeft=drag.scroll[0]-(e.clientX-drag.client[0]);viewport.scrollTop=drag.scroll[1]-(e.clientY-drag.client[1]);return;}
  const p=point(e);
  if(drag.type==="corner"){corners[drag.index]=p;planeSettings=null;fields={};changed();return;}
  const {key,kind,start}=drag;let b;
  if(drag.type==="draw")b=[start[0],start[1],p[0],p[1]];
  if(drag.type==="move"){
    b=drag.box.slice();const dx=Math.max(-b[0],Math.min(canvas.width-b[2],p[0]-start[0])),dy=Math.max(-b[1],Math.min(canvas.height-b[3],p[1]-start[1]));
    b=[b[0]+dx,b[1]+dy,b[2]+dx,b[3]+dy];
  }
  if(drag.type==="resize"){b=drag.box.slice();b[drag.handle===0||drag.handle===3?0:2]=p[0];b[drag.handle<2?1:3]=p[1];}
  b=[Math.min(b[0],b[2]),Math.min(b[1],b[3]),Math.max(b[0],b[2]),Math.max(b[1],b[3])];
  if(b[2]-b[0]<2||b[3]-b[1]<2)return;
  fields[key]??={label:labels[key],profile:defaultProfile(key)};
  fields[key][kind]=b.map((v,i)=>v/(i%2?canvas.height:canvas.width));changed();
};
canvas.onpointerup=e=>{if(drag)canvas.onpointermove(e);drag=null;if(canvas.hasPointerCapture(e.pointerId))canvas.releasePointerCapture(e.pointerId);};
canvas.onpointercancel=()=>{drag=null;};
canvas.onlostpointercapture=()=>{drag=null;};
// Release outside the canvas must never leave a ghost edit following the cursor.
window.addEventListener("pointerup",e=>{if(drag)canvas.onpointerup(e);});
window.addEventListener("pointercancel",()=>{drag=null;});
$("zoom").oninput=()=>{zoom();show();};$("fit").onclick=fit;
$("source").onclick=()=>{if(bitmap){setSource();status("Drag corner handles. Geometry changes discard old ROIs; re-rectify before export.");}};
$("reset").onclick=()=>{corners=[];invalidateGeometry();};
$("rectify").onclick=guard(()=>rectify(false));
for(const id of ["width","height","angle"])$(id).onchange=()=>{if(bitmap){invalidateGeometry();status("Geometry changed: rectify again; previous ROIs discarded.");}};
$("setCorner").onclick=guard(()=>{
  if(inPlane||!bitmap)throw Error("Switch to source corners first.");
  const i=+$("corner").value,p=[+$("cx").value,+$("cy").value];
  if(!corners[i]||!p.every(Number.isFinite)||p[0]<0||p[1]<0||p[0]>bitmap.width||p[1]>bitmap.height)throw Error("Invalid corner coordinates.");
  corners[i]=p;planeSettings=null;fields={};changed();
});
$("corner").onchange=sync;
$("field").onchange=$("kind").onchange=()=>{sync();show();};
$("side").onchange=()=>{fields={};populate();changed();};
$("profile").onchange=()=>{const f=fields[$("field").value];if(f){f.profile=$("profile").value;changed();}};
for(const id of ["template","version"])$(id).oninput=changed;
$("setBox").onclick=guard(()=>{
  if(!inPlane)throw Error("Rectify before editing canonical regions.");
  const b=["x0","y0","x1","y1"].map(id=>$(id).value===""?NaN:+$(id).value);
  if(!validPixelRegion(b,[base.width,base.height]))throw Error("Invalid normalized region or empty pixel crop.");
  const key=$("field").value;fields[key]??={label:labels[key],profile:defaultProfile(key)};
  fields[key][$("kind").value]=b;changed();
});
$("remove").onclick=()=>{const key=$("field").value,f=fields[key];if(f){delete f[$("kind").value];if(!f.region&&!f.labelRegion)delete fields[key];changed();}};
$("landmark").onchange=guard(()=>{
  const f=fields[$("field").value];if(!f?.labelRegion){$("landmark").checked=false;throw Error("Draw a verified printed-label ROI first.");}
  f.registrationLandmark=$("landmark").checked;changed();
});
function annotation(){
  if(!bitmap||!digest||!inPlane||!planeSettings||!$("verified").checked)throw Error("Verify the current canonical geometry and retained ROIs first.");
  if(!$("normalized").checked)validateCorners(corners);
  if(!Object.keys(fields).length||Object.values(fields).some(f=>!validPixelRegion(f.region,[base.width,base.height])||(f.labelRegion&&!validPixelRegion(f.labelRegion,[base.width,base.height]))))throw Error("Every retained field needs a valid nonempty value ROI.");
  if(!/^[a-zA-Z0-9_-]{1,80}$/.test($("template").value)||!$("version").value.trim())throw Error("Use a non-personal template ID and version.");
  if($("normalized").checked)return {schemaVersion:"normalized-card-rois/1",annotationVerified:true,
    sourceSha256:digest,coordinateFrame:"normalized_card_pixel_edges",
    imageSize:[bitmap.width,bitmap.height],side:$("side").value,templateId:$("template").value,
    templateVersion:$("version").value,fields:clone(fields),scope:"owner_rois_on_pre_normalized_reference_no_geometry"};
  return {schemaVersion:"manual-card-geometry/1",annotationVerified:true,sourceSha256:digest,
    coordinateFrame:"exif_corrected_image_pixel_edges",corners:clone(corners),planeSize:planeSettings.size.slice(),
    orientationDegreesCCW:planeSettings.angle,side:$("side").value,templateId:$("template").value,
    templateVersion:$("version").value,fields:clone(fields),scope:"manual_reference_only_not_official_template"};
}
function templateDefinition(){
  const a=annotation(),size=[base.width,base.height],landmarks=[];
  for(const [key,f] of Object.entries(a.fields))if(f.registrationLandmark&&f.labelRegion){
    const r=f.labelRegion;landmarks.push({field:key,text:labels[key],point:[(r[0]+r[2])/2,(r[1]+r[3])/2],region:r});
  }
  // Deliberately separate from the operational registry until visual approval.
  return {schemaVersion:"real-template-definition/1",id:a.templateId,version:a.templateVersion,side:a.side,
    status:"pending_owner_visual_approval",automaticRegistrationEnabled:false,
    canonical:{size,aspectRatio:size[0]/size[1],coordinateFrame:"oriented_card_normalized"},
    registration:{kind:"printed_label_landmarks",landmarks,identityVerification:"required_not_implemented_by_export"},
    fields:Object.fromEntries(Object.entries(a.fields).map(([k,f])=>[k,{region:f.region,
      ...(f.labelRegion?{labelRegion:f.labelRegion}:{}),label:labels[k],profile:f.profile,
      recognition:{languages:["fas","eng"],psm:6}}]))};
}
function download(value,name){
  const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:"application/json"})),a=document.createElement("a");
  a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$("download").onclick=guard(()=>{download(annotation(),$("normalized").checked?"normalized-card-rois.json":"private-card-geometry.json");status("Private annotation exported. Save outside Git.");});
$("exportTemplate").onclick=guard(()=>{download(templateDefinition(),"private-template-definition-draft.json");status("Unapproved definition exported; not an operational template. Owner visual approval and identity safeguards still required.");});
async function importAnnotation(file){
  if(!bitmap||!digest)throw Error("Load the matching source image before importing.");
  if(file.size>1024*1024)throw Error("Annotation exceeds 1 MiB.");
  const sourceAtStart=digest,loadAtStart=loading;
  const a=JSON.parse(await file.text());
  if(digest!==sourceAtStart||loading!==loadAtStart)throw Error("Source changed during import; load and review the matching source again.");
  if($("normalized").checked){
    if(a.schemaVersion!=="normalized-card-rois/1"||a.sourceSha256!==digest||a.coordinateFrame!=="normalized_card_pixel_edges"||
        JSON.stringify(a.imageSize)!==JSON.stringify([bitmap.width,bitmap.height])||!fieldsBySide[a.side])throw Error("Unsupported normalized annotation or source hash/frame/size mismatch.");
  }else{
  if(a.schemaVersion!=="manual-card-geometry/1"||a.sourceSha256!==digest||a.coordinateFrame!=="exif_corrected_image_pixel_edges")throw Error("Unsupported annotation or source hash/frame mismatch.");
  if(!fieldsBySide[a.side]||!Array.isArray(a.planeSize)||a.planeSize.length!==2||!a.planeSize.every(Number.isInteger)||
      a.planeSize.some(x=>x<64||x>2400)||a.planeSize[0]*a.planeSize[1]>4000000||![0,90,180,270].includes(a.orientationDegreesCCW))throw Error("Invalid imported plane or side.");
  validateCorners(a.corners);
  }
  if(!a.fields||typeof a.fields!=="object"||Array.isArray(a.fields)||Object.keys(a.fields).length>15)throw Error("Invalid imported fields.");
  const clean={};
  const importedSize=$("normalized").checked?[bitmap.width,bitmap.height]:
    a.orientationDegreesCCW%180?[a.planeSize[1],a.planeSize[0]]:a.planeSize;
  for(const [k,f] of Object.entries(a.fields)){
    if(!fieldsBySide[a.side].includes(k)||!f||!validPixelRegion(f.region,importedSize)||(f.labelRegion&&!validPixelRegion(f.labelRegion,importedSize))||
        !["text","latin","digits","mixed","plate"].includes(f.profile))throw Error("Invalid imported field region/profile.");
    clean[k]={region:f.region,label:labels[k],profile:f.profile,...(f.labelRegion?{labelRegion:f.labelRegion}:{}),
      ...(f.registrationLandmark?{registrationLandmark:true}:{})};
  }
  if(!/^[a-zA-Z0-9_-]{1,80}$/.test(a.templateId)||typeof a.templateVersion!=="string"||!a.templateVersion.trim())throw Error("Invalid imported template identity.");
  $("side").value=a.side;populate();
  if($("normalized").checked){
    corners=[];fields=clean;inPlane=true;base=bitmap;perspective=null;
    planeSettings={size:[bitmap.width,bitmap.height],angle:0};
    $("template").value=a.templateId;$("version").value=a.templateVersion;
    changed();fit();status("Normalized ROIs imported unchanged. Verification cleared; no warp or rotation applied.");return;
  }
  corners=clone(a.corners);
  $("width").value=a.planeSize[0];$("height").value=a.planeSize[1];$("angle").value=a.orientationDegreesCCW;
  $("template").value=a.templateId;$("version").value=a.templateVersion;
  fields=clean;rectify(true);status("Imported matching source. Verification cleared: visually review before re-export.");
}
$("import").onchange=async()=>{try{if($("import").files[0])await importAnnotation($("import").files[0]);}catch(e){$("verified").checked=false;status(e.message);}};
function crop(source,r){
  const box=pixelEdges(r,[source.width,source.height]),out=document.createElement("canvas");
  const x=box[0],y=box[1],w=box[2]-x,h=box[3]-y;
  out.width=w;out.height=h;out.getContext("2d").drawImage(source,x,y,w,h,0,0,w,h);return out;
}
function previews(){
  annotation();$("contact").replaceChildren();
  const add=(name,image)=>{
    const figure=document.createElement("figure"),caption=document.createElement("figcaption"),link=document.createElement("a");
    caption.textContent=name;link.textContent="Save private PNG";link.download=name+".png";link.href=image.toDataURL("image/png");
    figure.append(caption,image,link);$("contact").append(figure);
  };
  const copy=image=>{const c=document.createElement("canvas");c.width=image.width;c.height=image.height;c.getContext("2d").drawImage(image,0,0);return c;};
  if($("normalized").checked){
    add("normalized-reference-unchanged",copy(bitmap));show();add("field-roi-overlay",copy(canvas));
  }else{
  add("01-original-exif-corrected",copy(bitmap));
  const boundary=copy(bitmap),bc=boundary.getContext("2d");bc.strokeStyle="red";bc.lineWidth=3;bc.beginPath();corners.forEach((p,i)=>i?bc.lineTo(...p):bc.moveTo(...p));bc.closePath();bc.stroke();
  add("02-manually-verified-boundary",boundary);add("03-perspective-corrected",copy(perspective));
  add("04-orientation-corrected",copy(base));add("05-manual-reference-aligned",copy(base));show();add("06-field-roi-overlay",copy(canvas));
  }
  const sheet=document.createElement("canvas");sheet.width=900;sheet.height=Object.keys(fields).length*120;
  const s=sheet.getContext("2d");s.fillStyle="white";s.fillRect(0,0,sheet.width,sheet.height);
  Object.entries(fields).forEach(([key,f],i)=>{
    const c=crop(base,f.region);s.fillStyle="black";s.font="18px Arial";s.fillText(key,10,i*120+22);
    const scale=Math.min(680/c.width,90/c.height);s.drawImage(c,210,i*120+12,c.width*scale,c.height*scale);add("field-"+key,c);
  });add("07-field-contact-sheet",sheet);
  status("Private manual-reference previews generated locally; not automatic detections. Request owner visual approval.");
}
$("visuals").onclick=guard(previews);
populate();
inputMode();
