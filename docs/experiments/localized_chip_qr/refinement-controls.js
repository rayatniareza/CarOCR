"use strict";
(() => {
  const active = new Map();
  for (const card of document.querySelectorAll("article[data-source]")) {
    const source = refinementSources.find(row => row.sample === card.dataset.source);
    const family = card.querySelector(".family");
    const visible = card.querySelector(".visible");
    const button = card.querySelector(".confirm");
    const proposedFamily = {"Chip / wire-type": "wire", "QR-type": "qr"}[source.proposal];
    button.disabled = !proposedFamily;
    function update() {
      if (family.value || visible.value) {
        active.set(source.sample, {
          ...source, ownerFamily: family.value || null,
          featureVisuallyRecognizable: {yes: true, no: false, uncertain: "uncertain"}[visible.value] ?? null
        });
      } else {
        active.delete(source.sample);
      }
      document.getElementById("count").value = `${active.size} reviewed`;
    }
    button.onclick = () => { family.value = proposedFamily; update(); };
    family.onchange = visible.onchange = update;
  }
  document.getElementById("export").onclick = () => {
    const data = {
      schemaVersion: "owner-chip-qr-refinement-review/1",
      reviews: [...active.values()],
      unreviewed: refinementSources.filter(row => !active.has(row.sample)).map(row => row.sample),
      operationalActivation: false
    };
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: "application/json"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = "owner-chip-qr-refinement-review.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  };
})();
