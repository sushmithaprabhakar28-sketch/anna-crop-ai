/* Shared ANNA UI Utilities */

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(message, type = "info") {
  const container = document.getElementById("toastContainer");
  if (!container) return;
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity 0.25s";
    setTimeout(() => el.remove(), 260);
  }, 3400);
}

async function apiJson(url, options = {}) {
  const opts = { ...options };
  if (opts.body && !(opts.body instanceof FormData) && typeof opts.body !== "string") {
    opts.headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
    opts.body = JSON.stringify(opts.body);
  }
  const resp = await fetch(url, opts);
  let data = {};
  try {
    data = await resp.json();
  } catch {
    data = {};
  }
  if (!resp.ok) {
    throw new Error(data.error || `Request failed (${resp.status})`);
  }
  return data;
}

async function annaLogout() {
  try {
    await apiJson("/api/auth/logout", { method: "POST" });
    window.location.href = "/";
  } catch (err) {
    showToast(err.message, "error");
  }
}

function openModal(id) {
  const el = document.getElementById(id);
  if (el) {
    el.classList.add("open");
    el.setAttribute("aria-hidden", "false");
  }
}

function closeModal(id) {
  const el = document.getElementById(id);
  if (el) {
    el.classList.remove("open");
    el.setAttribute("aria-hidden", "true");
  }
}

function refreshIcons() {
  if (window.lucide && typeof window.lucide.createIcons === "function") {
    window.lucide.createIcons();
  }
}

document.addEventListener("DOMContentLoaded", () => {
  refreshIcons();

  // Mobile drawer
  const mobileBtn = document.getElementById("mobileMenuBtn");
  const drawer = document.getElementById("mobileDrawer");
  if (mobileBtn && drawer) {
    mobileBtn.addEventListener("click", () => {
      const isOpen = drawer.classList.toggle("open");
      mobileBtn.setAttribute("aria-expanded", String(isOpen));
    });
  }

  // Sign out button
  const logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) logoutBtn.addEventListener("click", annaLogout);

  // Generic modal close triggers
  document.querySelectorAll("[data-close]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.getAttribute("data-close")));
  });
  document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) closeModal(backdrop.id);
    });
  });

  // Feedback modal
  const openFb = document.getElementById("openFeedbackBtn");
  const closeFb = document.getElementById("closeFeedbackBtn");
  const fbForm = document.getElementById("feedbackForm");
  if (openFb) openFb.addEventListener("click", () => openModal("feedbackModal"));
  if (closeFb) closeFb.addEventListener("click", () => closeModal("feedbackModal"));
  if (fbForm) {
    fbForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await apiJson("/api/feedback", {
          method: "POST",
          body: {
            category: document.getElementById("fbCategory").value,
            rating: Number(document.getElementById("fbRating").value),
            message: document.getElementById("fbMessage").value.trim(),
          },
        });
        fbForm.reset();
        closeModal("feedbackModal");
        showToast("Thank you! Your feedback has been saved.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }
});
