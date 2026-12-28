document.addEventListener("DOMContentLoaded", () => {
  let charts = [];

  document.querySelectorAll("#adminTabs .tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#adminTabs .tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const key = btn.dataset.tab;
      document.querySelectorAll(".admin-pane").forEach((p) => (p.style.display = "none"));
      document.getElementById(`adminPane${key.charAt(0).toUpperCase() + key.slice(1)}`).style.display = "block";
    });
  });

  async function loadAdmin() {
    const data = await apiJson("/api/admin/overview");
    const st = data.stats;
    document.getElementById("adminStatsGrid").innerHTML = [
      ["Registered Users", st.users],
      ["Supported Crops", st.crops],
      ["Disease Profiles", st.diseases],
      ["Total Leaf Scans", st.scans],
    ].map(([label, val]) => `
      <div class="card kpi-card">
        <div class="kpi-top"><span>${label}</span></div>
        <div class="kpi-value">${val}</div>
      </div>
    `).join("");

    // Users table
    document.getElementById("adminUsersTable").innerHTML = `
      <table class="data-table">
        <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Location</th><th>Status</th><th>Action</th></tr></thead>
        <tbody>${data.users.map((u) => `
          <tr>
            <td><strong>${escapeHtml(u.full_name)}</strong></td>
            <td>${escapeHtml(u.email)}</td>
            <td><span class="badge ${u.role === "admin" ? "badge-green" : "badge-neutral"}">${escapeHtml(u.role)}</span></td>
            <td>${escapeHtml(u.location)}</td>
            <td><span class="badge ${u.is_active ? "badge-green" : "badge-red"}">${u.is_active ? "Active" : "Disabled"}</span></td>
            <td><button type="button" class="btn btn-secondary btn-sm" data-toggle-user="${u.id}">${u.is_active ? "Disable" : "Activate"}</button></td>
          </tr>`).join("")}
        </tbody>
      </table>`;
    document.querySelectorAll("[data-toggle-user]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await apiJson(`/api/admin/users/${btn.dataset.toggleUser}/toggle`, { method: "PATCH" });
          showToast("User status updated.", "success");
          loadAdmin();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    // Crops table & dropdown
    document.getElementById("adCropId").innerHTML = data.crops.map((c) => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join("");
    document.getElementById("adminCropsTable").innerHTML = `
      <table class="data-table">
        <thead><tr><th>Name</th><th>Kannada</th><th>Scientific</th><th>Season</th></tr></thead>
        <tbody>${data.crops.map((c) => `
          <tr><td><strong>${escapeHtml(c.name)}</strong></td><td>${escapeHtml(c.name_kn)}</td><td><em>${escapeHtml(c.scientific_name)}</em></td><td>${escapeHtml(c.season)}</td></tr>`).join("")}
        </tbody>
      </table>`;

    // Diseases table
    document.getElementById("adminDiseasesTable").innerHTML = `
      <table class="data-table">
        <thead><tr><th>Crop</th><th>Name</th><th>Class Key</th><th>Severity</th><th>Action</th></tr></thead>
        <tbody>${data.diseases.map((d) => `
          <tr>
            <td>${escapeHtml(d.crop_name)}</td>
            <td><strong>${escapeHtml(d.name)}</strong></td>
            <td><code style="font-size:.78rem;">${escapeHtml(d.class_key)}</code></td>
            <td><span class="badge ${d.is_healthy ? "badge-green" : "badge-amber"}">${escapeHtml(d.severity)}</span></td>
            <td><button type="button" class="btn btn-danger btn-sm" data-del-dis="${d.id}">Delete</button></td>
          </tr>`).join("")}
        </tbody>
      </table>`;
    document.querySelectorAll("[data-del-dis]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!confirm("Delete this disease entry?")) return;
        try {
          await apiJson(`/api/admin/diseases/${btn.dataset.delDis}`, { method: "DELETE" });
          showToast("Disease deleted.", "success");
          loadAdmin();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    // Scans table
    document.getElementById("adminScansTable").innerHTML = `
      <table class="data-table">
        <thead><tr><th>ID</th><th>User</th><th>Crop</th><th>Result</th><th>Mode</th><th>Confidence</th><th>Report</th></tr></thead>
        <tbody>${data.scans.map((s) => `
          <tr>
            <td>#${s.id}</td>
            <td>${escapeHtml(s.user_name || "Guest")}</td>
            <td>${escapeHtml(s.crop_name)}</td>
            <td>${escapeHtml(s.disease_name)}</td>
            <td><span class="badge ${s.prediction_mode === "ml_model" ? "badge-green" : "badge-neutral"}">${escapeHtml(s.prediction_mode)}</span></td>
            <td>${s.confidence !== null ? (s.confidence * 100).toFixed(1) + "%" : "—"}</td>
            <td><a href="/report/${s.id}" class="btn btn-secondary btn-sm">Open</a></td>
          </tr>`).join("") || `<tr><td colspan="7" class="text-muted">No scans logged yet.</td></tr>`}
        </tbody>
      </table>`;

    // Posts moderation
    document.getElementById("adminPostsTable").innerHTML = `
      <table class="data-table">
        <thead><tr><th>Title</th><th>Author</th><th>Crop</th><th>Status</th><th>Moderate</th></tr></thead>
        <tbody>${data.posts.map((p) => `
          <tr>
            <td><strong>${escapeHtml(p.title)}</strong></td>
            <td>${escapeHtml(p.author_name)}</td>
            <td>${escapeHtml(p.crop_tag)}</td>
            <td><span class="badge ${p.status === "Published" ? "badge-green" : "badge-amber"}">${escapeHtml(p.status)}</span></td>
            <td class="flex gap-1">
              <button type="button" class="btn btn-secondary btn-sm" data-post-st="Published" data-pid="${p.id}">Publish</button>
              <button type="button" class="btn btn-danger btn-sm" data-post-st="Hidden" data-pid="${p.id}">Hide</button>
            </td>
          </tr>`).join("")}
        </tbody>
      </table>`;
    document.querySelectorAll("[data-post-st]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await apiJson(`/api/admin/posts/${btn.dataset.pid}/status`, {
          method: "PATCH",
          body: { status: btn.dataset.postSt },
        });
        showToast("Post moderation updated.", "success");
        loadAdmin();
      });
    });

    // Feedback
    document.getElementById("adminFeedbackTable").innerHTML = `
      <table class="data-table">
        <thead><tr><th>Sender</th><th>Category</th><th>Rating</th><th>Message</th><th>Status</th><th>Update</th></tr></thead>
        <tbody>${data.feedback.map((f) => `
          <tr>
            <td>${escapeHtml(f.name)}</td>
            <td>${escapeHtml(f.category)}</td>
            <td>${f.rating}/5</td>
            <td style="max-width:300px;">${escapeHtml(f.message)}</td>
            <td><span class="badge ${f.status === "Resolved" ? "badge-green" : "badge-amber"}">${escapeHtml(f.status)}</span></td>
            <td><button type="button" class="btn btn-secondary btn-sm" data-fb-res="${f.id}">Mark Resolved</button></td>
          </tr>`).join("")}
        </tbody>
      </table>`;
    document.querySelectorAll("[data-fb-res]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await apiJson(`/api/admin/feedback/${btn.dataset.fbRes}/status`, {
          method: "PATCH",
          body: { status: "Resolved" },
        });
        showToast("Feedback marked resolved.", "success");
        loadAdmin();
      });
    });

    // Charts
    if (window.Chart) {
      charts.forEach((c) => c.destroy());
      charts = [];
      const sev = data.charts.diseases_by_severity;
      charts.push(new Chart(document.getElementById("adminSeverityChart"), {
        type: "doughnut",
        data: {
          labels: sev.map((x) => x.label),
          datasets: [{ data: sev.map((x) => x.count), backgroundColor: ["#b53f34", "#d97706", "#b4690e", "#2e8453", "#25638f"], borderWidth: 0 }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
      }));
      const sc = data.charts.scans_by_crop;
      charts.push(new Chart(document.getElementById("adminScansChart"), {
        type: "bar",
        data: {
          labels: sc.length ? sc.map((x) => x.label) : ["No scans yet"],
          datasets: [{ label: "Scans", data: sc.length ? sc.map((x) => x.count) : [0], backgroundColor: "#163f2b", borderRadius: 8 }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
      }));
    }
  }

  document.getElementById("adminAddCropForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiJson("/api/admin/crops", {
        method: "POST",
        body: {
          name: document.getElementById("acName").value.trim(),
          name_kn: document.getElementById("acNameKn").value.trim(),
          scientific_name: document.getElementById("acSci").value.trim(),
          season: document.getElementById("acSeason").value.trim(),
          description: document.getElementById("acDesc").value.trim(),
        },
      });
      e.target.reset();
      showToast("Crop added to catalog!", "success");
      loadAdmin();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("adminAddDiseaseForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiJson("/api/admin/diseases", {
        method: "POST",
        body: {
          crop_id: Number(document.getElementById("adCropId").value),
          name: document.getElementById("adName").value.trim(),
          class_key: document.getElementById("adKey").value.trim(),
          pathogen_type: document.getElementById("adPathogen").value.trim(),
          severity: document.getElementById("adSeverity").value,
          is_healthy: document.getElementById("adHealthy").checked,
          summary: document.getElementById("adSummary").value.trim(),
          symptoms: document.getElementById("adSymptoms").value.trim(),
          causes: document.getElementById("adCauses").value.trim(),
          management: document.getElementById("adMgmt").value.trim(),
          prevention: document.getElementById("adPrev").value.trim(),
        },
      });
      e.target.reset();
      showToast("Disease entry saved!", "success");
      loadAdmin();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  loadAdmin().catch((err) => showToast(err.message, "error"));
});
