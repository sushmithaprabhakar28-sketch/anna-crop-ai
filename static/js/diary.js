document.addEventListener("DOMContentLoaded", () => {
  const cropsRow = document.getElementById("farmerCropsRow");
  const filterCrop = document.getElementById("diaryFilterCrop");
  const entryCropSelect = document.getElementById("eCropId");
  const entriesList = document.getElementById("diaryEntriesList");
  const compareLeft = document.getElementById("compareLeft");
  const compareRight = document.getElementById("compareRight");
  const compareResult = document.getElementById("compareResult");

  let allEntries = [];

  function statusBadge(s) {
    if (s === "Healthy" || s === "Recovering") return "badge-green";
    if (s === "At Risk" || s === "Issue") return "badge-red";
    return "badge-amber";
  }

  async function loadCrops() {
    const data = await apiJson("/api/crops");
    const crops = data.crops || [];
    if (!crops.length) {
      cropsRow.innerHTML = `<div class="card empty-state" style="grid-column:1/-1;"><h3>No crops registered yet</h3><p class="text-sm mt-1 mb-0">Click <strong>+ Register Crop</strong> to begin tracking a plot.</p></div>`;
    } else {
      cropsRow.innerHTML = crops.map((c) => `
        <div class="card">
          <div class="flex items-center justify-between gap-1 mb-1">
            <span class="badge ${statusBadge(c.health_status)}">${escapeHtml(c.health_status)}</span>
            <button type="button" class="btn btn-ghost btn-sm" data-del-crop="${c.id}" style="color:var(--danger-600);padding:.25rem .5rem;">Remove</button>
          </div>
          <h3>${escapeHtml(c.nickname)}</h3>
          <p class="text-sm" style="color:var(--leaf-600);font-weight:600;margin:.2rem 0 0;">${escapeHtml(c.crop_type)}${c.variety ? " · " + escapeHtml(c.variety) : ""}</p>
          <p class="text-muted text-sm mt-1 mb-0">${escapeHtml(c.plot_name || "Main Field")} · ${c.area_acres || 0} acres · ${c.entry_count || 0} diary entries</p>
        </div>
      `).join("");

      cropsRow.querySelectorAll("[data-del-crop]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!confirm("Remove this crop block and its diary entries?")) return;
          try {
            await apiJson(`/api/crops/${btn.dataset.delCrop}`, { method: "DELETE" });
            showToast("Crop removed.", "success");
            refreshAll();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });
    }

    const opts = crops.map((c) => `<option value="${c.id}">${escapeHtml(c.nickname)} (${escapeHtml(c.crop_type)})</option>`).join("");
    filterCrop.innerHTML = `<option value="">All Registered Crops</option>${opts}`;
    entryCropSelect.innerHTML = opts || `<option value="">Register a crop first</option>`;
  }

  async function loadEntries() {
    const cid = filterCrop.value;
    const data = await apiJson(cid ? `/api/diary?crop_id=${encodeURIComponent(cid)}` : "/api/diary");
    allEntries = data.entries || [];

    if (!allEntries.length) {
      entriesList.innerHTML = `<div class="card empty-state" style="grid-column:1/-1;"><h3>No diary entries yet</h3><p class="text-sm mt-1 mb-0">Log your first crop observation with optional leaf photos.</p></div>`;
    } else {
      entriesList.innerHTML = allEntries.map((e) => `
        <article class="card">
          ${e.image_path ? `<img src="${escapeHtml(e.image_path)}" alt="${escapeHtml(e.title)}" style="width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:12px;margin-bottom:.85rem;">` : ""}
          <div class="flex items-center justify-between gap-1 flex-wrap mb-1">
            <div class="flex gap-1">
              <span class="badge badge-neutral">${escapeHtml(e.crop_nickname)}</span>
              <span class="badge ${statusBadge(e.condition_tag)}">${escapeHtml(e.condition_tag)}</span>
            </div>
            <span class="text-muted" style="font-size:.78rem;">${escapeHtml(e.observed_at)} · ${escapeHtml(e.stage)}</span>
          </div>
          <h3 style="font-size:1.1rem;">${escapeHtml(e.title)}</h3>
          <p class="text-muted text-sm mt-1">${escapeHtml(e.observation)}</p>
          <button type="button" class="btn btn-ghost btn-sm" data-del-entry="${e.id}" style="color:var(--danger-600);padding-left:0;">Delete Entry</button>
        </article>
      `).join("");

      entriesList.querySelectorAll("[data-del-entry]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!confirm("Delete this diary entry?")) return;
          try {
            await apiJson(`/api/diary/${btn.dataset.delEntry}`, { method: "DELETE" });
            showToast("Observation deleted.", "success");
            loadEntries();
          } catch (err) {
            showToast(err.message, "error");
          }
        });
      });
    }

    const withPhotos = allEntries.filter((e) => e.image_path);
    const photoOpts = withPhotos.map((e) => `<option value="${e.id}">${escapeHtml(e.observed_at)} — ${escapeHtml(e.title)}</option>`).join("");
    compareLeft.innerHTML = photoOpts || `<option value="">Need at least 2 entries with photos</option>`;
    compareRight.innerHTML = photoOpts || `<option value="">Need at least 2 entries with photos</option>`;
    if (withPhotos.length >= 2) {
      compareLeft.selectedIndex = withPhotos.length - 1;
      compareRight.selectedIndex = 0;
    }
  }

  async function refreshAll() {
    await loadCrops();
    await loadEntries();
  }

  document.getElementById("compareBtn").addEventListener("click", () => {
    const left = allEntries.find((e) => String(e.id) === compareLeft.value);
    const right = allEntries.find((e) => String(e.id) === compareRight.value);
    if (!left || !right) {
      showToast("Add at least two diary entries with photos to compare.", "error");
      return;
    }
    compareResult.style.display = "grid";
    compareResult.innerHTML = [left, right].map((e, i) => `
      <div class="card" style="padding:1rem;">
        <span class="badge ${i === 0 ? "badge-neutral" : "badge-green"} mb-1">${i === 0 ? "Earlier Photo" : "Latest Photo"} · ${escapeHtml(e.observed_at)}</span>
        <img src="${escapeHtml(e.image_path)}" alt="${escapeHtml(e.title)}" style="width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:10px;margin:.5rem 0;">
        <strong class="text-sm">${escapeHtml(e.title)}</strong>
        <p class="text-muted text-sm mt-1 mb-0">${escapeHtml(e.observation)}</p>
      </div>
    `).join("");
  });

  document.getElementById("openCropModalBtn").addEventListener("click", () => openModal("cropModal"));
  document.getElementById("openEntryModalBtn").addEventListener("click", () => openModal("entryModal"));
  filterCrop.addEventListener("change", loadEntries);

  document.getElementById("addCropForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiJson("/api/crops", {
        method: "POST",
        body: {
          nickname: document.getElementById("cNickname").value.trim(),
          crop_type: document.getElementById("cType").value,
          variety: document.getElementById("cVariety").value.trim(),
          plot_name: document.getElementById("cPlot").value.trim(),
          area_acres: document.getElementById("cArea").value,
          planted_date: document.getElementById("cDate").value,
          health_status: document.getElementById("cStatus").value,
          notes: document.getElementById("cNotes").value.trim(),
        },
      });
      e.target.reset();
      closeModal("cropModal");
      showToast("Crop registered!", "success");
      refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("addEntryForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData();
    fd.append("farmer_crop_id", document.getElementById("eCropId").value);
    fd.append("title", document.getElementById("eTitle").value.trim());
    fd.append("observed_at", document.getElementById("eDate").value);
    fd.append("stage", document.getElementById("eStage").value);
    fd.append("condition_tag", document.getElementById("eTag").value);
    fd.append("observation", document.getElementById("eObs").value.trim());
    const f = document.getElementById("eImage").files[0];
    if (f) fd.append("image", f);
    try {
      await apiJson("/api/diary", { method: "POST", body: fd });
      e.target.reset();
      closeModal("entryModal");
      showToast("Observation saved!", "success");
      refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  refreshAll().catch((err) => showToast(err.message, "error"));
});
