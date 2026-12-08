"use strict";
(() => {
  const data=globalThis.localizedReviewData,reviews={};
  function record(sample,patch) {
    const source=data.sources.find(s=>s.sample===sample);
    if(!source)throw Error("Unknown source");
    reviews[sample]={...(reviews[sample]||{family:"unknown",decision:"Unknown",normalizedSuitable:null}),...patch};
    const article=document.querySelector(`[data-source="${sample}"]`);
    article.classList.add("reviewed");
    article.querySelector(".state").textContent="نظر ثبت شد؛ JSON را برای نگهداری ذخیره کنید.";
    document.getElementById("reviewCount").textContent=Object.keys(reviews).length+" / "+data.sources.length+" بررسی شده";
  }
  for(const article of document.querySelectorAll("article[data-source]")) {
    const sample=article.dataset.source,source=data.sources.find(s=>s.sample===sample);
    const selector=article.querySelector(".family"),unsuitable=article.querySelector(".unsuitable");
    if(!source.selectedCandidateId){unsuitable.checked=true;unsuitable.disabled=true;}
    article.querySelector(".confirm").onclick=()=>{
      const decision=source.proposed.decision,family=source.proposed.family;
      selector.value=decision==="Ambiguous" ? "ambiguous" : family;
      record(sample,{family,decision,normalizedSuitable:source.selectedCandidateId ? !unsuitable.checked : false,action:"confirm_proposal"});
    };
    selector.onchange=()=>{
      if(!selector.value)return;
      const selection=selector.value;
      const family=selection==="ambiguous" ? "unknown" : selection;
      record(sample,{family,decision:selection==="ambiguous" ? "Ambiguous" : selection==="unknown" ? "Unknown" : selection==="wire" ? "Chip / wire-type" : "QR-type",
        normalizedSuitable:source.selectedCandidateId ? !unsuitable.checked : false,action:"owner_correction"});
    };
    article.querySelector(".unknown").onclick=()=>{selector.value="unknown";record(sample,{family:"unknown",decision:"Unknown",action:"owner_unknown"});};
    unsuitable.onchange=()=>record(sample,{normalizedSuitable:source.selectedCandidateId ? !unsuitable.checked : false});
  }
  function exportData() {
    return {schemaVersion:data.schemaVersion,createdAt:new Date().toISOString(),
      searchRegion:data.searchRegion,searchRegionOwnerApproved:document.getElementById("approveSearch").checked,
      canonicalFamilyIdentifiersUnchanged:true,exactPrintedLayoutId:null,operationalActivation:false,
      classifications:data.sources.filter(s=>reviews[s.sample]).map(s=>({...s,owner:reviews[s.sample]})),
      unreviewedSources:data.sources.filter(s=>!reviews[s.sample]).map(s=>s.sample),
      note:"Family evidence only; not field ROI, layout, normalization or operational approval"};
  }
  document.getElementById("export").onclick=()=>{
    const blob=new Blob([JSON.stringify(exportData(),null,2)],{type:"application/json"}),url=URL.createObjectURL(blob);
    const a=document.createElement("a");a.href=url;a.download="owner-localized-chip-qr-"+new Date().toISOString().replace(/[:.]/g,"-")+".json";a.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  };
  globalThis.localizedReview={exportData,reviewedCount:()=>Object.keys(reviews).length};
})();
