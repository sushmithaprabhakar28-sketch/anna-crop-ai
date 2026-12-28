document.addEventListener("DOMContentLoaded", () => {
  const container = document.getElementById("weatherContainer");
  const form = document.getElementById("weatherSearchForm");
  const cityInput = document.getElementById("cityInput");

  function alertClass(sev) {
    if (sev === "high") return "alert-red";
    if (sev === "medium") return "alert-amber";
    return "alert-green";
  }

  function renderWeather(data) {
    if (data.status !== "live" || !data.current) {
      container.innerHTML = `
        <div class="alert alert-amber mb-3">
          <div>
            <strong>Weather Service Offline:</strong> ${escapeHtml(data.source || "Unable to reach Open-Meteo.")}
            ANNA does not fabricate live temperature or rainfall values. Check your connection and retry.
          </div>
        </div>
        ${(data.alerts || []).map((a) => `
          <div class="card mb-2">
            <h3>${escapeHtml(a.title)}</h3>
            <p class="text-muted text-sm mt-1 mb-0">${escapeHtml(a.message)} — <strong>${escapeHtml(a.action)}</strong></p>
          </div>
        `).join("")}
      `;
      return;
    }

    const c = data.current;
    container.innerHTML = `
      <div class="weather-hero-card mb-3">
        <div>
          <span class="badge" style="background:rgba(255,255,255,.16);color:#dcf7e5;margin-bottom:.7rem;">${escapeHtml(data.source)}</span>
          <h2 style="color:#fff;font-size:1.75rem;">${escapeHtml(c.location)}</h2>
          <p style="color:#cbe2d3;margin:.2rem 0 0;">${escapeHtml(c.condition)} · Feels like ${c.feels_like_c}°C</p>
        </div>
        <div style="text-align:right;">
          <div class="weather-temp">${c.temperature_c}°C</div>
          <div class="text-sm" style="color:#cbe2d3;margin-top:.35rem;">
            Humidity <strong>${c.humidity_pct}%</strong> · Rain <strong>${c.precipitation_mm} mm</strong> · Wind <strong>${c.wind_kmh} km/h</strong>
          </div>
        </div>
      </div>

      <h2 class="mb-2" style="font-size:1.4rem;">Crop Monitoring Alerts</h2>
      <div class="grid-2 mb-3">
        ${(data.alerts || []).map((a) => `
          <div class="alert ${alertClass(a.severity)}" style="flex-direction:column;gap:.35rem;">
            <strong style="font-size:.98rem;">${escapeHtml(a.title)}</strong>
            <span class="text-sm">${escapeHtml(a.message)}</span>
            <span class="text-sm" style="font-weight:600;margin-top:.2rem;">Recommended: ${escapeHtml(a.action)}</span>
          </div>
        `).join("")}
      </div>

      <h2 class="mb-2" style="font-size:1.4rem;">7-Day Agricultural Forecast</h2>
      <div class="forecast-strip">
        ${(data.forecast || []).map((d) => `
          <div class="forecast-day">
            <div class="text-sm" style="font-weight:700;color:var(--forest-900);">${escapeHtml(d.date.slice(5))}</div>
            <div class="text-muted mt-1" style="font-size:.76rem;">${escapeHtml(d.condition)}</div>
            <div class="mt-2" style="font-family:var(--font-mono);font-size:1rem;font-weight:600;">${d.temp_max}° / ${d.temp_min}°</div>
            <div class="badge ${d.rain_mm >= 5 ? "badge-blue" : "badge-neutral"} mt-2">${d.rain_mm} mm · ${d.rain_prob}%</div>
          </div>
        `).join("")}
      </div>
    `;
  }

  async function loadWeather(city = "") {
    container.innerHTML = `<div class="card empty-state"><span class="spinner" style="color:var(--forest-900);width:26px;height:26px;"></span><p class="mt-2 mb-0">Fetching live weather...</p></div>`;
    try {
      const qs = city ? `?city=${encodeURIComponent(city)}` : "";
      const data = await apiJson(`/api/weather${qs}`);
      renderWeather(data);
    } catch (err) {
      showToast(err.message, "error");
      container.innerHTML = `<div class="alert alert-red">${escapeHtml(err.message)}</div>`;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    loadWeather(cityInput.value.trim());
  });

  loadWeather();
});
