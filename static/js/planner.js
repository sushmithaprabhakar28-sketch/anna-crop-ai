document.addEventListener("DOMContentLoaded", () => {
  const listEl = document.getElementById("plannerTasksList");
  const tipsEl = document.getElementById("farmingTipsList");
  const cropSel = document.getElementById("tCropId");
  let allTasks = [];
  let filter = "all";

  function priorityBadge(p) {
    if (p === "High") return "badge-red";
    if (p === "Medium") return "badge-amber";
    return "badge-neutral";
  }

  function renderTasks() {
    const rows = allTasks.filter((t) => {
      if (filter === "pending") return !t.is_completed;
      if (filter === "done") return Boolean(t.is_completed);
      return true;
    });
    if (!rows.length) {
      listEl.innerHTML = `<div class="empty-state"><h3>No reminders here</h3><p class="text-sm mt-1 mb-0">Add a watering, inspection, or nutrition reminder.</p></div>`;
      return;
    }
    listEl.innerHTML = rows.map((t) => `
      <div class="task-item ${t.is_completed ? "done" : ""}">
        <div class="flex gap-2" style="align-items:flex-start;">
          <input type="checkbox" data-toggle="${t.id}" ${t.is_completed ? "checked" : ""} style="width:19px;height:19px;margin-top:3px;accent-color:var(--leaf-600);cursor:pointer;">
          <div>
            <strong class="task-title" style="display:block;">${escapeHtml(t.title)}</strong>
            <div class="flex gap-1 flex-wrap mt-1">
              <span class="badge badge-green">${escapeHtml(t.category)}</span>
              <span class="badge ${priorityBadge(t.priority)}">${escapeHtml(t.priority)}</span>
              <span class="badge badge-neutral">Due ${escapeHtml(t.due_date)}</span>
              ${t.crop_nickname ? `<span class="badge badge-blue">${escapeHtml(t.crop_nickname)}</span>` : ""}
              ${t.recurrence && t.recurrence !== "Once" ? `<span class="badge badge-neutral">↻ ${escapeHtml(t.recurrence)}</span>` : ""}
            </div>
            ${t.description ? `<p class="text-muted text-sm mt-1 mb-0">${escapeHtml(t.description)}</p>` : ""}
          </div>
        </div>
        <button type="button" class="btn btn-ghost btn-sm" data-del="${t.id}" style="color:var(--danger-600);">Delete</button>
      </div>
    `).join("");

    listEl.querySelectorAll("[data-toggle]").forEach((cb) => {
      cb.addEventListener("change", async () => {
        try {
          await apiJson(`/api/planner/${cb.dataset.toggle}/toggle`, { method: "PATCH" });
          loadPlanner();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
    listEl.querySelectorAll("[data-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await apiJson(`/api/planner/${btn.dataset.del}`, { method: "DELETE" });
          showToast("Reminder deleted.", "success");
          loadPlanner();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  }

  async function loadPlanner() {
    const [planData, cropData] = await Promise.all([apiJson("/api/planner"), apiJson("/api/crops")]);
    allTasks = planData.tasks || [];
    renderTasks();

    tipsEl.innerHTML = (planData.tips || []).map((tip) => `
      <div class="card mb-2" style="padding:1rem;">
        <div class="flex items-center justify-between gap-1 mb-1">
          <span class="badge badge-green">${escapeHtml(tip.category)}</span>
          <span class="text-muted" style="font-size:.75rem;">${escapeHtml(tip.season)}</span>
        </div>
        <strong class="text-sm" style="display:block;">${escapeHtml(tip.title)}</strong>
        <p class="text-muted text-sm mt-1 mb-0">${escapeHtml(tip.body)}</p>
      </div>
    `).join("");

    cropSel.innerHTML = `<option value="">General Farm Task</option>` + (cropData.crops || [])
      .map((c) => `<option value="${c.id}">${escapeHtml(c.nickname)}</option>`).join("");
  }

  document.querySelectorAll("[data-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-filter]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      filter = btn.dataset.filter;
      renderTasks();
    });
  });

  document.getElementById("openTaskModalBtn").addEventListener("click", () => {
    document.getElementById("tDueDate").value = new Date().toISOString().slice(0, 10);
    openModal("taskModal");
  });

  document.getElementById("addTaskForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await apiJson("/api/planner", {
        method: "POST",
        body: {
          title: document.getElementById("tTitle").value.trim(),
          category: document.getElementById("tCategory").value,
          priority: document.getElementById("tPriority").value,
          due_date: document.getElementById("tDueDate").value,
          recurrence: document.getElementById("tRecurrence").value,
          farmer_crop_id: document.getElementById("tCropId").value || null,
          description: document.getElementById("tDesc").value.trim(),
        },
      });
      e.target.reset();
      closeModal("taskModal");
      showToast("Reminder added!", "success");
      loadPlanner();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  loadPlanner().catch((err) => showToast(err.message, "error"));
});
