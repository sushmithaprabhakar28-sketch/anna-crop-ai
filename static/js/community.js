document.addEventListener("DOMContentLoaded", () => {
  const feedEl = document.getElementById("communityFeed");
  const cropFilter = document.getElementById("commCropFilter");
  const user = window.ANNA_CURRENT_USER || null;
  let activeType = "all";

  function typeBadge(t) {
    if (t === "Tip") return "badge-green";
    if (t === "Question") return "badge-amber";
    if (t === "Success") return "badge-blue";
    return "badge-neutral";
  }

  async function loadPosts() {
    const params = new URLSearchParams({ crop: cropFilter.value, type: activeType });
    const data = await apiJson(`/api/community/posts?${params}`);
    const posts = data.posts || [];
    if (!posts.length) {
      feedEl.innerHTML = `<div class="card empty-state"><h3>No discussions yet</h3><p class="text-sm mt-1 mb-0">Start the conversation with your question or field tip.</p></div>`;
      return;
    }
    feedEl.innerHTML = posts.map((p) => `
      <article class="card">
        <div class="flex items-center justify-between flex-wrap gap-1 mb-1">
          <div class="flex items-center gap-1 flex-wrap">
            <span class="badge ${typeBadge(p.post_type)}">${escapeHtml(p.post_type)}</span>
            <span class="badge badge-neutral">${escapeHtml(p.crop_tag)}</span>
            ${p.author_role === "admin" ? `<span class="badge badge-green">Agronomist</span>` : ""}
          </div>
          <span class="text-muted" style="font-size:.78rem;">${escapeHtml(p.author_name)} · ${escapeHtml(p.created_at.slice(0, 10))}</span>
        </div>
        <h3 style="font-size:1.22rem;">${escapeHtml(p.title)}</h3>
        <p class="text-muted mt-1" style="white-space:pre-line;">${escapeHtml(p.body)}</p>
        ${p.image_path ? `<img src="${escapeHtml(p.image_path)}" alt="${escapeHtml(p.title)}" style="max-height:320px;border-radius:14px;margin-top:.75rem;object-fit:cover;">` : ""}

        <div class="flex items-center gap-2 mt-2 pt-2" style="border-top:1px solid var(--border);padding-top:.85rem;">
          <button type="button" class="btn btn-secondary btn-sm" data-like="${p.id}">
            ${p.liked_by_me ? "♥ Helpful" : "♡ Helpful"} (${p.likes_count})
          </button>
          <span class="text-muted text-sm">${(p.replies || []).length} replies</span>
        </div>

        <div class="mt-2">
          ${(p.replies || []).map((r) => `
            <div class="card card-cream mb-1" style="padding:.8rem 1rem;">
              <div class="flex items-center justify-between gap-1 mb-1">
                <strong class="text-sm">${escapeHtml(r.author_name)} ${r.author_role === "admin" ? `<span class="badge badge-green">Agronomist</span>` : ""}</strong>
                <span class="text-muted" style="font-size:.72rem;">${escapeHtml(r.created_at.slice(0, 10))}</span>
              </div>
              <p class="text-sm mb-0">${escapeHtml(r.body)}</p>
            </div>
          `).join("")}

          ${user ? `
            <form class="flex gap-1 mt-2" data-reply-form="${p.id}">
              <input class="input" required placeholder="Share a helpful reply...">
              <button type="submit" class="btn btn-primary btn-sm">Reply</button>
            </form>
          ` : `<p class="text-muted text-sm mt-2 mb-0"><a href="/login?next=/community" style="color:var(--leaf-600);font-weight:600;">Sign in</a> to reply or upvote.</p>`}
        </div>
      </article>
    `).join("");

    feedEl.querySelectorAll("[data-like]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!user) {
          showToast("Sign in to mark posts helpful.", "info");
          return;
        }
        try {
          await apiJson(`/api/community/posts/${btn.dataset.like}/like`, { method: "POST" });
          loadPosts();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    feedEl.querySelectorAll("[data-reply-form]").forEach((form) => {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const input = form.querySelector("input");
        try {
          await apiJson(`/api/community/posts/${form.dataset.replyForm}/reply`, {
            method: "POST",
            body: { body: input.value.trim() },
          });
          showToast("Reply posted!", "success");
          loadPosts();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  }

  document.querySelectorAll("[data-ptype]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-ptype]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeType = btn.dataset.ptype;
      loadPosts();
    });
  });
  cropFilter.addEventListener("change", loadPosts);

  const openBtn = document.getElementById("openPostModalBtn");
  if (openBtn) openBtn.addEventListener("click", () => openModal("postModal"));

  const postForm = document.getElementById("addPostForm");
  if (postForm) {
    postForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const fd = new FormData();
      fd.append("title", document.getElementById("pTitle").value.trim());
      fd.append("crop_tag", document.getElementById("pCrop").value);
      fd.append("post_type", document.getElementById("pType").value);
      fd.append("body", document.getElementById("pBody").value.trim());
      const f = document.getElementById("pImage").files[0];
      if (f) fd.append("image", f);
      try {
        await apiJson("/api/community/posts", { method: "POST", body: fd });
        postForm.reset();
        closeModal("postModal");
        showToast("Published to ANNA Community!", "success");
        loadPosts();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  loadPosts().catch((err) => showToast(err.message, "error"));
});
