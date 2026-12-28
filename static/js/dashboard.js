document.addEventListener("DOMContentLoaded", async () => {
  try {
    const data = await apiJson("/api/dashboard/farmer");
    const s = data.summary;
    document.getElementById("kpiCrops").textContent = s.total_crops;
    document.getElementById("kpiScans").textContent = s.total_scans;
    document.getElementById("kpiHealthy").textContent = s.healthy_scans;
    document.getElementById("kpiDisease").textContent = s.disease_scans;
    if (s.demo_scans > 0) {
      document.getElementById("kpiDemoNote").textContent = `${s.demo_scans} Demo Mode scan(s) logged`;
    }

    // Recent Scans
    const scansEl = document.getElementById("recentScansList");
    if (!data.recent_scans.length) {
      scansEl.innerHTML = `<div class="empty-state"><p class="text-sm mb-0">No leaf scans yet. Try the <a href="/scanner" style="color:var(--leaf-600);font-weight:600;">AI Leaf Scanner</a>.</p></div>`;
    } else {
      scansEl.innerHTML = data.recent_scans.map((sc) => `
        <a href="/report/${sc.id}" class="flex items-center justify-between gap-2" style="padding:.7rem 0;border-bottom:1px solid var(--border);">
          <div class="flex items-center gap-2">
            <img src="${escapeHtml(sc.image_path)}" alt="" style="width:46px;height:46px;border-radius:10px;object-fit:cover;">
            <div>
              <strong class="text-sm" style="display:block;">${escapeHtml(sc.crop_name)}</strong>
              <span class="text-muted" style="font-size:.78rem;">${escapeHtml(sc.disease_name)}</span>
            </div>
          </div>
          <span class="badge ${sc.prediction_mode === "ml_model" ? (sc.is_healthy ? "badge-green" : "badge-amber") : "badge-neutral"}">
            ${sc.prediction_mode === "ml_model" ? (sc.confidence * 100).toFixed(1) + "%" : "Demo"}
          </span>
        </a>
      `).join("");
    }

    // Recent Diary
    const diaryEl = document.getElementById("recentDiaryList");
    if (!data.recent_diary.length) {
      diaryEl.innerHTML = `<div class="empty-state"><p class="text-sm mb-0">No diary observations recorded yet.</p></div>`;
    } else {
      diaryEl.innerHTML = data.recent_diary.map((d) => `
        <div class="flex items-center justify-between gap-2" style="padding:.72rem 0;border-bottom:1px solid var(--border);">
          <div>
            <strong class="text-sm" style="display:block;">${escapeHtml(d.title)}</strong>
            <span class="text-muted" style="font-size:.78rem;">${escapeHtml(d.crop_nickname)} · ${escapeHtml(d.observed_at)}</span>
          </div>
          <span class="badge badge-neutral">${escapeHtml(d.condition_tag)}</span>
        </div>
      `).join("");
    }

    // Charts via Chart.js
    if (window.Chart) {
      const statusRows = data.charts.crop_status;
      new Chart(document.getElementById("chartCropStatus"), {
        type: "doughnut",
        data: {
          labels: statusRows.length ? statusRows.map((r) => r.label) : ["No Crops Yet"],
          datasets: [{
            data: statusRows.length ? statusRows.map((r) => r.count) : [1],
            backgroundColor: statusRows.length ? ["#2e8453", "#b4690e", "#b53f34", "#25638f"] : ["#e5ded1"],
            borderWidth: 0,
          }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
      });

      const bd = data.charts.scan_breakdown;
      new Chart(document.getElementById("chartScanBreakdown"), {
        type: "bar",
        data: {
          labels: ["Healthy (ML)", "Disease (ML)", "Demo Mode (Pending)"],
          datasets: [{
            label: "Scans",
            data: [bd.healthy, bd.disease, bd.demo],
            backgroundColor: ["#2e8453", "#b4690e", "#94a399"],
            borderRadius: 8,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
        },
      });
    }
  } catch (err) {
    showToast(err.message, "error");
  }
});
