document.addEventListener("DOMContentLoaded", () => {
  const messagesEl = document.getElementById("chatMessages");
  const suggestionsEl = document.getElementById("suggestionList");
  const chatForm = document.getElementById("chatForm");
  const chatInput = document.getElementById("chatInput");
  const langEnBtn = document.getElementById("langEn");
  const langKnBtn = document.getElementById("langKn");
  const langLabel = document.getElementById("chatLangLabel");
  const ttsToggle = document.getElementById("ttsToggle");
  const micBtn = document.getElementById("micBtn");
  const clearBtn = document.getElementById("clearChatBtn");

  let lang = "en";
  let recognition = null;

  function speakText(text) {
    if (!ttsToggle.checked || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = lang === "kn" ? "kn-IN" : "en-IN";
    utter.rate = 0.96;
    window.speechSynthesis.speak(utter);
  }

  function appendMessage(role, text, meta = "") {
    const bubble = document.createElement("div");
    bubble.className = `msg ${role === "user" ? "msg-user" : "msg-assistant"}`;
    bubble.textContent = text;
    if (meta && role === "assistant") {
      const m = document.createElement("div");
      m.className = "msg-meta";
      m.innerHTML = `<span>${escapeHtml(meta)}</span>`;
      const speakBtn = document.createElement("button");
      speakBtn.type = "button";
      speakBtn.textContent = "🔊 Listen";
      speakBtn.style.cssText = "background:none;border:none;color:var(--leaf-600);cursor:pointer;font-size:.75rem;font-weight:600;padding:0;";
      speakBtn.addEventListener("click", () => {
        if ("speechSynthesis" in window) {
          window.speechSynthesis.cancel();
          const u = new SpeechSynthesisUtterance(text);
          u.lang = lang === "kn" ? "kn-IN" : "en-IN";
          window.speechSynthesis.speak(u);
        }
      });
      m.appendChild(speakBtn);
      bubble.appendChild(m);
    }
    messagesEl.appendChild(bubble);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  async function loadSuggestions() {
    try {
      const data = await apiJson(`/api/ask/suggestions?lang=${lang}`);
      suggestionsEl.innerHTML = data.suggestions
        .map((q) => `<button type="button" class="suggestion-btn">${escapeHtml(q)}</button>`)
        .join("");
      suggestionsEl.querySelectorAll(".suggestion-btn").forEach((btn) => {
        btn.addEventListener("click", () => sendMessage(btn.textContent));
      });
    } catch {
      suggestionsEl.innerHTML = "";
    }
  }

  async function loadHistory() {
    try {
      const data = await apiJson("/api/ask/history");
      messagesEl.innerHTML = "";
      if (!data.history.length) {
        appendMessage(
          "assistant",
          lang === "kn"
            ? "ನಮಸ್ಕಾರ! ನಾನು ANNA, ನಿಮ್ಮ ಕೃಷಿ ಸಹಾಯಕ. ಬೆಳೆ ರೋಗಗಳು, ನೀರಾವರಿ ಅಥವಾ ಹವಾಮಾನ ಕುರಿತು ಕೇಳಿ."
            : "Namaskara! I’m ANNA, your agricultural crop health assistant. Ask about tomato blight, rice blast, watering habits, or leaf photography tips.",
          "ANNA Assistant"
        );
        return;
      }
      data.history.forEach((h) => appendMessage(h.role, h.message, h.role === "assistant" ? "Saved History" : ""));
    } catch {
      appendMessage("assistant", "Namaskara! How can I help your crops today?", "ANNA Assistant");
    }
  }

  async function sendMessage(text) {
    const clean = (text || "").trim();
    if (!clean) return;
    chatInput.value = "";
    appendMessage("user", clean);

    const thinking = document.createElement("div");
    thinking.className = "msg msg-assistant";
    thinking.textContent = lang === "kn" ? "ಯೋಚಿಸುತ್ತಿದೆ..." : "Checking crop library...";
    messagesEl.appendChild(thinking);
    messagesEl.scrollTop = messagesEl.scrollHeight;

    try {
      const data = await apiJson("/api/ask", {
        method: "POST",
        body: { message: clean, lang },
      });
      thinking.remove();
      appendMessage("assistant", data.reply, data.source);
      speakText(data.reply);
    } catch (err) {
      thinking.remove();
      showToast(err.message, "error");
    }
  }

  function setLang(newLang) {
    lang = newLang;
    langEnBtn.classList.toggle("active", lang === "en");
    langKnBtn.classList.toggle("active", lang === "kn");
    langLabel.textContent = lang === "kn" ? "ಕನ್ನಡ (Kannada Mode)" : "English Mode";
    chatInput.placeholder = lang === "kn"
      ? "ಬೆಳೆ ರೋಗ ಅಥವಾ ಲಕ್ಷಣದ ಬಗ್ಗೆ ಕೇಳಿ..."
      : "Ask about tomato blight, rice blast, watering, weather...";
    loadSuggestions();
  }

  langEnBtn.addEventListener("click", () => setLang("en"));
  langKnBtn.addEventListener("click", () => setLang("kn"));

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(chatInput.value);
  });

  clearBtn.addEventListener("click", async () => {
    try {
      await apiJson("/api/ask/clear", { method: "POST" });
      loadHistory();
      showToast("Conversation cleared.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Voice input via Web Speech API
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    micBtn.title = "Voice input not supported in this browser";
    micBtn.style.opacity = "0.5";
  }
  micBtn.addEventListener("click", () => {
    if (!SpeechRec) {
      showToast("Voice recognition is best supported in Chrome or Edge.", "error");
      return;
    }
    if (recognition) {
      recognition.stop();
      recognition = null;
      micBtn.classList.remove("btn-danger");
      return;
    }
    recognition = new SpeechRec();
    recognition.lang = lang === "kn" ? "kn-IN" : "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    micBtn.classList.add("btn-danger");
    showToast(lang === "kn" ? "ಮಾತನಾಡಿ..." : "Listening...", "info");

    recognition.onresult = (event) => {
      const spoken = event.results[0][0].transcript;
      chatInput.value = spoken;
      sendMessage(spoken);
    };
    recognition.onerror = () => showToast("Could not capture audio. Please try again.", "error");
    recognition.onend = () => {
      micBtn.classList.remove("btn-danger");
      recognition = null;
    };
    recognition.start();
  });

  loadSuggestions();
  loadHistory();
});
