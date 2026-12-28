document.addEventListener("DOMContentLoaded", () => {
  const grid = document.getElementById("diseaseGrid");
  const searchEl = document.getElementById("expSearch");
  const cropEl = document.getElementById("expCrop");
  const sevEl = document.getElementById("expSeverity");
  const modalBody = document.getElementById("diseaseModalBody");
  const closeBtn = document.getElementById("closeDiseaseModal");

  let currentList = [];

  function sevBadge(sev) {
    if (sev === "None") return "badge-green";
    if (sev === "Critical" || sev === "High") return "badge-red";
    return "badge-amber";
  }

  function openDetail(item) {
    modalBody.innerHTML = `
      <img src="${escapeHtml(item.image_url)}" alt="${escapeHtml(item.name)}" style="width:100%;max-height:280px;object-fit:cover;border-radius:14px;margin-bottom:1.1rem;">
      <div class="flex items-center gap-1 flex-wrap mb-1">
        <span class="badge badge-green">${escapeHtml(item.crop_name)}</span>
        <span class="badge ${sevBadge(item.severity)}">${item.is_healthy ? "Healthy Baseline" : escapeHtml(item.severity) + " Severity"}</span>
        <span class="badge badge-neutral">${escapeHtml(item.pathogen_type)}</span>
      </div>
      <h2>${escapeHtml(item.name)}</h2>
      ${item.name_kn ? `<p style="color:var(--leaf-600);font-weight:600;margin:.2rem 0 .8rem;">${escapeHtml(item.name_kn)}</p>` : ""}
      <p class="text-muted">${escapeHtml(item.summary)}</p>

      <h3 class="mt-2" style="font-size:1.05rem;">Symptoms</h3>
      <p class="text-sm text-muted mt-1">${escapeHtml(item.symptoms)}</p>

      <h3 class="mt-2" style="font-size:1.05rem;">Possible Causes</h3>
      <p class="text-sm text-muted mt-1">${escapeHtml(item.causes)}</p>

      <h3 class="mt-2" style="font-size:1.05rem;">Management</h3>
      <p class="text-sm text-muted mt-1">${escapeHtml(item.management)}</p>

      <h3 class="mt-2" style="font-size:1.05rem;">Prevention</h3>
      <p class="text-sm text-muted mt-1">${escapeHtml(item.prevention)}</p>

      ${item.optimal_conditions ? `<div class="card card-cream mt-2" style="padding:.85rem;"><strong class="text-sm">Favorable Conditions:</strong> <span class="text-sm text-muted">${escapeHtml(item.optimal_conditions)}</span></div>` : ""}

      <div class="flex gap-1 flex-wrap mt-3">
        <a href="/scanner" class="btn btn-primary">Scan a Leaf</a>
        <a href="/ask" class="btn btn-secondary">Ask ANNA About This</a>
      </div>
    `;
    openModal("diseaseModal");
  }

  async function loadDiseases() {
    const params = new URLSearchParams({
      crop: cropEl.value,
      severity: sevEl.value,
      q: searchEl.value.trim(),
    });
    try {
      const data = await apiJson(`/api/explorer/diseases?${params}`);
      currentList = data.diseases || [];
      if (!currentList.length) {
        grid.innerHTML = `<div class="card empty-state" style="grid-column:1/-1;"><h3>No matching entries</h3><p class="text-sm mt-1 mb-0">Try clearing the search term or choosing All Crops.</p></div>`;
        return;
      }
      grid.innerHTML = currentList.map((d, idx) => `
        <article class="card card-hover" data-idx="${idx}" style="cursor:pointer;">
          <img src="${escapeHtml(d.image_url)}" alt="${escapeHtml(d.name)}" class="crop-card-img">
          <div class="flex items-center justify-between gap-1 mb-1">
            <span class="badge badge-neutral">${escapeHtml(d.crop_name)}</span>
            <span class="badge ${sevBadge(d.severity)}">${d.is_healthy ? "Healthy" : escapeHtml(d.severity)}</span>
          </div>
          <h3 style="font-size:1.15rem;">${escapeHtml(d.name)}</h3>
          ${d.name_kn ? `<p class="text-sm" style="color:var(--leaf-600);font-weight:600;margin:.15rem 0 0;">${escapeHtml(d.name_kn)}</p>` : ""}
          <p class="text-muted text-sm mt-1 mb-0">${escapeHtml(d.summary)}</p>
        </article>
      `).join("");
      grid.querySelectorAll("article").forEach((card) => {
        card.addEventListener("click", () => openDetail(currentList[Number(card.dataset.idx)]));
      });
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  let debounce;
  searchEl.addEventListener("input", () => {
    clearTimeout(debounce);
    debounce = setTimeout(loadDiseases, 220);
  });
  cropEl.addEventListener("change", loadDiseases);
  sevEl.addEventListener("change", loadDiseases);
  if (closeBtn) closeBtn.addEventListener("click", () => closeModal("diseaseModal"));

  loadDiseases();
});
