document.addEventListener("DOMContentLoaded", () => {
  const tabUpload = document.getElementById("tabUpload");
  const tabCamera = document.getElementById("tabCamera");
  const uploadPane = document.getElementById("uploadPane");
  const cameraPane = document.getElementById("cameraPane");
  const dropzone = document.getElementById("dropzone");
  const imageInput = document.getElementById("imageInput");
  const previewBox = document.getElementById("previewBox");
  const previewImg = document.getElementById("previewImg");
  const scanForm = document.getElementById("scanForm");
  const analyzeBtn = document.getElementById("analyzeBtn");
  const clearScanBtn = document.getElementById("clearScanBtn");
  const resultEmpty = document.getElementById("resultEmpty");
  const resultBody = document.getElementById("resultBody");

  const startCamBtn = document.getElementById("startCameraBtn");
  const captureBtn = document.getElementById("captureBtn");
  const stopCamBtn = document.getElementById("stopCameraBtn");
  const cameraWrap = document.getElementById("cameraWrap");
  const cameraVideo = document.getElementById("cameraVideo");
  const cameraCanvas = document.getElementById("cameraCanvas");

  let selectedFile = null;
  let cameraStream = null;

  function stopCamera() {
    if (cameraStream) {
      cameraStream.getTracks().forEach((t) => t.stop());
      cameraStream = null;
    }
    cameraWrap.style.display = "none";
    captureBtn.disabled = true;
    stopCamBtn.disabled = true;
  }

  function showPreview(file) {
    selectedFile = file;
    const url = URL.createObjectURL(file);
    previewImg.src = url;
    previewBox.style.display = "grid";
  }

  tabUpload.addEventListener("click", () => {
    stopCamera();
    tabUpload.classList.add("active");
    tabCamera.classList.remove("active");
    uploadPane.style.display = "block";
    cameraPane.style.display = "none";
  });

  tabCamera.addEventListener("click", () => {
    tabCamera.classList.add("active");
    tabUpload.classList.remove("active");
    uploadPane.style.display = "none";
    cameraPane.style.display = "block";
  });

  dropzone.addEventListener("click", () => imageInput.click());
  imageInput.addEventListener("change", () => {
    if (imageInput.files && imageInput.files[0]) {
      const f = imageInput.files[0];
      if (!["image/png", "image/jpeg", "image/webp"].includes(f.type)) {
        showToast("Unsupported format. Use PNG, JPG, JPEG, or WEBP.", "error");
        return;
      }
      showPreview(f);
    }
  });

  ["dragenter", "dragover"].forEach((ev) => {
    dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
  });
  ["dragleave", "drop"].forEach((ev) => {
    dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
    });
  });
  dropzone.addEventListener("drop", (e) => {
    const f = e.dataTransfer?.files?.[0];
    if (f) {
      if (!["image/png", "image/jpeg", "image/webp"].includes(f.type)) {
        showToast("Unsupported image format.", "error");
        return;
      }
      showPreview(f);
    }
  });

  startCamBtn.addEventListener("click", async () => {
    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 960 } },
        audio: false,
      });
      cameraVideo.srcObject = cameraStream;
      cameraWrap.style.display = "grid";
      captureBtn.disabled = false;
      stopCamBtn.disabled = false;
    } catch {
      showToast("Camera permission denied or unavailable. Please upload a photo instead.", "error");
    }
  });

  captureBtn.addEventListener("click", () => {
    if (!cameraStream) return;
    cameraCanvas.width = cameraVideo.videoWidth || 1024;
    cameraCanvas.height = cameraVideo.videoHeight || 768;
    const ctx = cameraCanvas.getContext("2d");
    ctx.drawImage(cameraVideo, 0, 0, cameraCanvas.width, cameraCanvas.height);
    cameraCanvas.toBlob((blob) => {
      if (!blob) return;
      const file = new File([blob], "camera_leaf.jpg", { type: "image/jpeg" });
      showPreview(file);
      stopCamera();
      showToast("Leaf photo captured!", "success");
    }, "image/jpeg", 0.92);
  });

  stopCamBtn.addEventListener("click", stopCamera);

  clearScanBtn.addEventListener("click", () => {
    stopCamera();
    selectedFile = null;
    imageInput.value = "";
    previewBox.style.display = "none";
    document.getElementById("scanNotes").value = "";
    resultBody.style.display = "none";
    resultEmpty.style.display = "block";
  });

  function renderResult(data) {
    const isDemo = data.prediction_mode !== "ml_model";
    const confPct = data.confidence !== null && data.confidence !== undefined
      ? (data.confidence * 100).toFixed(1)
      : null;
    const m = data.image_metrics || {};

    let alertHtml = "";
    if (isDemo) {
      alertHtml = `<div class="alert alert-amber mb-2"><strong>Demo Mode — Model Unavailable:</strong> ${escapeHtml(data.status_message)}</div>`;
    } else if (data.low_confidence_warning) {
      alertHtml = `<div class="alert alert-amber mb-2"><strong>Low Confidence Warning:</strong> ${escapeHtml(data.status_message)}</div>`;
    } else {
      alertHtml = `<div class="alert alert-green mb-2">${escapeHtml(data.status_message)}</div>`;
    }

    const badgeClass = isDemo ? "badge-neutral" : (data.is_healthy ? "badge-green" : "badge-amber");
    const badgeLabel = isDemo ? "Demo Mode · No Prediction Fabricated" : (data.is_healthy ? "Healthy Leaf" : "Disease Detected");

    let topHtml = "";
    if (Array.isArray(data.top_predictions) && data.top_predictions.length > 0) {
      topHtml = `<div class="mt-2"><strong class="text-sm">Top Model Probabilities</strong>${data.top_predictions.map((p) => `
        <div class="mt-1">
          <div class="flex justify-between text-sm">
            <span>${escapeHtml(p.label.replace(/___/g, " — ").replace(/_/g, " "))}</span>
            <strong style="font-family:var(--font-mono);">${(p.confidence * 100).toFixed(1)}%</strong>
          </div>
          <div class="conf-track"><div class="conf-fill" style="width:${(p.confidence * 100).toFixed(1)}%;"></div></div>
        </div>`).join("")}</div>`;
    }

    resultBody.innerHTML = `
      ${alertHtml}
      <div class="flex items-center justify-between flex-wrap gap-1">
        <span class="badge ${badgeClass}">${badgeLabel}</span>
        ${confPct !== null ? `<strong style="font-family:var(--font-mono);font-size:1.15rem;">${confPct}%</strong>` : `<span class="text-muted text-sm">Confidence: N/A</span>`}
      </div>
      <h2 class="mt-2" style="font-size:1.55rem;">${escapeHtml(data.disease_name)}</h2>
      <p class="text-muted text-sm mt-1">Crop: <strong>${escapeHtml(data.crop_name)}</strong> · Report #ANNA-${String(data.scan_id).padStart(4, "0")}</p>
      ${topHtml}

      <div class="mt-3">
        <strong class="text-sm">Real Image Quality Diagnostics (${escapeHtml(m.engine || "Pillow")})</strong>
        <div class="metric-grid">
          <div class="metric-chip"><small>Status</small><strong>${escapeHtml(m.quality_status || "Good")}</strong></div>
          <div class="metric-chip"><small>Brightness</small><strong>${m.brightness_pct ?? "—"}%</strong></div>
          <div class="metric-chip"><small>Green Area</small><strong>${m.green_coverage_pct !== null && m.green_coverage_pct !== undefined ? m.green_coverage_pct + "%" : "N/A"}</strong></div>
          <div class="metric-chip"><small>Brown / Yellow</small><strong>${m.necrotic_brown_pct !== null && m.necrotic_brown_pct !== undefined ? m.necrotic_brown_pct + "% / " + m.chlorotic_yellow_pct + "%" : "N/A"}</strong></div>
        </div>
        ${m.quality_note ? `<p class="text-muted text-sm mt-1">${escapeHtml(m.quality_note)}</p>` : ""}
      </div>

      <div class="card card-cream mt-3" style="padding:1rem;">
        <strong class="text-sm">Next Steps</strong>
        <p class="text-sm text-muted mt-1 mb-0" style="white-space:pre-line;">${escapeHtml(data.management)}</p>
      </div>

      <div class="flex gap-1 flex-wrap mt-3">
        <a href="${data.report_url}" class="btn btn-primary">Open Full Report</a>
        <a href="${data.pdf_url}" class="btn btn-secondary">Download PDF</a>
        <a href="/explorer" class="btn btn-ghost">Disease Explorer</a>
      </div>
    `;
    resultEmpty.style.display = "none";
    resultBody.style.display = "block";
    refreshIcons();
  }

  scanForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      showToast("Please upload or capture a leaf image first.", "error");
      return;
    }
    const fd = new FormData();
    fd.append("image", selectedFile);
    fd.append("crop_name", document.getElementById("cropName").value);
    fd.append("notes", document.getElementById("scanNotes").value.trim());

    const orig = analyzeBtn.innerHTML;
    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = `<span class="spinner"></span> Analyzing...`;

    try {
      const data = await apiJson("/api/scan", { method: "POST", body: fd });
      renderResult(data);
      showToast("Scan saved and diagnostic report ready!", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.innerHTML = orig;
      refreshIcons();
    }
  });
});
