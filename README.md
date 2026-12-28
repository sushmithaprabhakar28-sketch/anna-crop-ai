# ANNA — AI Powered Crop Disease Identification Application

> **"Every Leaf Has a Story. ANNA Helps You Understand It."**

ANNA is a modular, production-structured agricultural AI platform built with **HTML, CSS, JavaScript, Python Flask, SQLite, OpenCV, Pillow, ReportLab**, and an honest **TensorFlow/Keras** ML integration layer.

## Core Modules

1. **ANNA AI Leaf Scanner (`/scanner`)** — Drag-and-drop upload or live camera capture, secure format/payload validation, OpenCV/Pillow image clarity & foliar hue diagnostics, real TensorFlow/Keras inference when a trained model is loaded, low-confidence warning, and transparent **Demo Mode** when no model file is deployed.
2. **Crop Health Report (`/report/<id>`)** — Structured diagnostic report with symptoms, causes, management, prevention, real image quality metrics, print view, and downloadable **PDF report generation** (`/api/scans/<id>/pdf`).
3. **Ask ANNA (`/ask`)** — Bilingual (**English & Kannada / ಕನ್ನಡ**) agricultural chatbot grounded in the SQLite crop & disease library, suggested questions, browser microphone voice input, and text-to-speech playback.
4. **Crop Health Diary (`/diary`)** — Register field blocks, log dated observation notes with optional leaf photographs, and compare earlier vs. latest photos side-by-side.
5. **Disease Explorer (`/explorer`)** — Searchable, filterable crop-wise disease reference library with severity indicators and detail modals.
6. **Smart Weather (`/weather`)** — Live current weather & 7-day forecast via Open-Meteo API (no API key needed) paired with automatic fungal, rain-splash, and whitefly monitoring alerts.
7. **Crop Care Planner (`/planner`)** — Maintenance reminders for watering, inspection, nutrition, and treatment alongside seasonal farming tips.
8. **ANNA Community (`/community`)** — Farmer discussions, image-based queries, replies, and helpful upvotes.
9. **Farmer Dashboard (`/dashboard`)** — Real SQLite KPIs, recent scans & diary notes, and interactive Chart.js graphs.
10. **Admin Console (`/admin`)** — User activation/deactivation, crop catalog management, disease database CRUD, detection records, community moderation, feedback review, and analytics.

## Starter Accounts

| Role | Email | Password |
| :--- | :--- | :--- |
| Farmer | `farmer@anna.ag` | `AnnaFarmer@2026` |
| Admin | `admin@anna.ag` | `AnnaAdmin@2026` |

## Running Locally (Windows)

```powershell
cd C:\Users\l\.gemini\antigravity\scratch\anna
.\.venv\Scripts\python.exe app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Connecting Your Trained TensorFlow/Keras Model

1. Place your trained model at `ml/model/anna_model.keras` (or `.h5`).
2. Verify `ml/class_labels.json` matches your model's exact class index order and preprocessing scaling.
3. Install TensorFlow inside a compatible Python environment (typically Python 3.10–3.12):
   ```powershell
   pip install tensorflow>=2.16.0
   ```
4. Restart Flask. The top status banner automatically switches from **Demo Mode Active** to **Live ML Active**, and scans run genuine Keras inference with real softmax confidence scores.

Alternatively, train a MobileNetV2 classifier directly from your image dataset folders using:

```powershell
python ml/train_template.py
```

## Security & Integrity Notes

- Never fabricates disease labels or confidence scores when the ML model is unavailable.
- Secure uploads validate file extensions, MIME types, 10 MB size limit, verify binary image integrity with Pillow, re-encode JPEGs cleanly, and rename files using UUIDs.
- Passwords are hashed using Werkzeug `scrypt`/`pbkdf2` hashing and sessions use HTTP-only `Lax` cookies.
- All database access uses parameterized SQLite queries.
