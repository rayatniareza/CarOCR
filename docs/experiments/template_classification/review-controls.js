"use strict";
(() => {
  const data=globalThis.classificationReviewData, reviews={};
  function record(sample,patch) {
    const source=data.sources.find(s=>s.sample===sample);
    if(!source)throw Error("Unknown source");
    reviews[sample]={...(reviews[sample]||{family:"unknown",layoutId:null,normalizedCandidateSuitable:null}),...patch};
    const article=document.querySelector(`[data-source="${sample}"]`);
    article.classList.add("reviewed");
    article.querySelector(".state").textContent="نظر مالک ثبت شد؛ برای نگهداری JSON را ذخیره کنید.";
    document.getElementById("reviewCount").textContent=Object.keys(reviews).length+" / "+data.sources.length+" بررسی شده";
  }
  for(const article of document.querySelectorAll("article[data-source]")) {
    const sample=article.dataset.source, source=data.sources.find(s=>s.sample===sample);
    if(!source.selectedCandidateId) {
      article.querySelector(".unsuitable").checked=true;
      article.querySelector(".unsuitable").disabled=true;
    }
    article.querySelector(".confirm").onclick=()=>{
      const family=source.proposed.status==="Identified" ? source.proposed.proposedFamily : "unknown";
      article.querySelector(".family").value=family;
      record(sample,{family,layoutId:source.proposed.proposedLayoutId,decision:"confirmed_proposal",
        normalizedCandidateSuitable:source.selectedCandidateId ? !article.querySelector(".unsuitable").checked : false});
    };
    article.querySelector(".family").onchange=e=>{
      if(!e.target.value)return;
      record(sample,{family:e.target.value,layoutId:null,decision:"owner_corrected",
        normalizedCandidateSuitable:source.selectedCandidateId ? !article.querySelector(".unsuitable").checked : false});
    };
    article.querySelector(".unknown").onclick=()=>{
      article.querySelector(".family").value="unknown";
      record(sample,{family:"unknown",layoutId:null,decision:"owner_unknown"});
    };
    article.querySelector(".variant").oninput=e=>record(sample,{layoutId:e.target.value.trim()||null,decision:"owner_layout_variant"});
    article.querySelector(".unsuitable").onchange=e=>record(sample,{normalizedCandidateSuitable:source.selectedCandidateId ? !e.target.checked : false});
  }
  function exportData() {
    return {schemaVersion:data.schemaVersion,createdAt:new Date().toISOString(),
      annotationAssociation:{...data.roiAssociation,ownerConfirmed:document.getElementById("association").checked},
      recommendedReferences:[...document.querySelectorAll(".referenceApproval")].map(e=>({templateId:e.dataset.template,ownerConfirmed:e.checked})),
      classifications:data.sources.filter(s=>reviews[s.sample]).map(s=>({...s,owner:reviews[s.sample]})),
      unreviewedSources:data.sources.filter(s=>!reviews[s.sample]).map(s=>s.sample),
      operationalActivation:false,note:"Owner family/layout review only; not ROI approval, OCR accuracy or operational activation"};
  }
  document.getElementById("export").onclick=()=>{
    const blob=new Blob([JSON.stringify(exportData(),null,2)],{type:"application/json"});
    const url=URL.createObjectURL(blob),a=document.createElement("a");
    a.href=url;a.download="owner-card-layout-classifications-"+new Date().toISOString().replace(/[:.]/g,"-")+".json";a.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  };
  globalThis.classificationReview={exportData,reviewedCount:()=>Object.keys(reviews).length};
})();
