document.addEventListener("DOMContentLoaded", () => {
  const errBox = document.getElementById("authError");
  const showError = (msg) => {
    if (!errBox) return;
    errBox.textContent = msg;
    errBox.style.display = "flex";
  };

  const loginForm = document.getElementById("loginForm");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      errBox.style.display = "none";
      const btn = loginForm.querySelector("button[type=submit]");
      btn.disabled = true;
      try {
        const res = await apiJson("/api/auth/login", {
          method: "POST",
          body: {
            email: document.getElementById("loginEmail").value.trim(),
            password: document.getElementById("loginPassword").value,
          },
        });
        const nextUrl = loginForm.dataset.next || (res.user.role === "admin" ? "/admin" : "/dashboard");
        window.location.href = nextUrl;
      } catch (err) {
        showError(err.message);
        btn.disabled = false;
      }
    });
  }

  const registerForm = document.getElementById("registerForm");
  if (registerForm) {
    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      errBox.style.display = "none";
      const btn = registerForm.querySelector("button[type=submit]");
      btn.disabled = true;
      try {
        await apiJson("/api/auth/register", {
          method: "POST",
          body: {
            full_name: document.getElementById("regName").value.trim(),
            email: document.getElementById("regEmail").value.trim(),
            location: document.getElementById("regLocation").value.trim(),
            farm_size: document.getElementById("regSize").value.trim(),
            preferred_lang: document.getElementById("regLang").value,
            password: document.getElementById("regPassword").value,
          },
        });
        window.location.href = registerForm.dataset.next || "/dashboard";
      } catch (err) {
        showError(err.message);
        btn.disabled = false;
      }
    });
  }
});
