import json
import uuid
from datetime import datetime
from flask import Blueprint, jsonify, request, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from database.db import get_db, utc_now_iso
from services.security import get_current_user, login_required, admin_required, save_validated_image
from services.ml_service import ml_service
from services.pdf_service import generate_scan_pdf
from services.weather_service import fetch_weather
from services.assistant_service import answer_question, SUGGESTED_QUESTIONS

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _clean_str(val, max_len=500):
    if val is None:
        return ""
    return str(val).strip()[:max_len]


# ---------------------------------------------------------------------------
# Health / Public Live Stats
# ---------------------------------------------------------------------------
@api_bp.route("/status")
def status():
    db = get_db()
    return jsonify({
        "app": Config.APP_NAME,
        "ml_model": ml_service.status(),
        "stats": {
            "crops": db.execute("SELECT COUNT(*) FROM crop_catalog WHERE is_supported = 1").fetchone()[0],
            "diseases": db.execute("SELECT COUNT(*) FROM diseases WHERE is_healthy = 0").fetchone()[0],
            "scans": db.execute("SELECT COUNT(*) FROM scans").fetchone()[0],
            "healthy_scans": db.execute("SELECT COUNT(*) FROM scans WHERE is_healthy = 1 AND prediction_mode = 'ml_model'").fetchone()[0],
            "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "community_posts": db.execute("SELECT COUNT(*) FROM community_posts WHERE status = 'Published'").fetchone()[0],
        },
    })


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
@api_bp.route("/auth/me")
def auth_me():
    user = get_current_user()
    return jsonify({"user": user})


@api_bp.route("/auth/register", methods=["POST"])
def auth_register():
    data = request.get_json(silent=True) or {}
    full_name = _clean_str(data.get("full_name"), 120)
    email = _clean_str(data.get("email"), 160).lower()
    password = str(data.get("password") or "")
    location = _clean_str(data.get("location"), 140) or "Karnataka, India"
    preferred_lang = "kn" if data.get("preferred_lang") == "kn" else "en"
    farm_size = _clean_str(data.get("farm_size"), 60)

    if len(full_name) < 2:
        return jsonify({"error": "Please enter your full name."}), 400
    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters long."}), 400

    db = get_db()
    existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        return jsonify({"error": "An account with this email already exists."}), 409

    now = utc_now_iso()
    cur = db.execute(
        """INSERT INTO users (full_name, email, password_hash, role, location, preferred_lang, farm_size, created_at)
           VALUES (?, ?, ?, 'farmer', ?, ?, ?, ?)""",
        (full_name, email, generate_password_hash(password), location, preferred_lang, farm_size, now),
    )
    db.commit()

    session.clear()
    session["user_id"] = cur.lastrowid
    session.permanent = True

    user = get_current_user()
    return jsonify({"message": "Account created successfully.", "user": user}), 201


@api_bp.route("/auth/login", methods=["POST"])
def auth_login():
    data = request.get_json(silent=True) or {}
    email = _clean_str(data.get("email"), 160).lower()
    password = str(data.get("password") or "")

    db = get_db()
    row = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not check_password_hash(row["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401
    if not row["is_active"]:
        return jsonify({"error": "This account has been deactivated. Contact an administrator."}), 403

    session.clear()
    session["user_id"] = row["id"]
    session.permanent = True
    return jsonify({"message": "Signed in successfully.", "user": get_current_user()})


@api_bp.route("/auth/logout", methods=["POST"])
def auth_logout():
    session.clear()
    return jsonify({"message": "Signed out."})


# ---------------------------------------------------------------------------
# 1. ANNA AI Leaf Scanner & 2. Crop Health Report
# ---------------------------------------------------------------------------
@api_bp.route("/scan", methods=["POST"])
def run_scan():
    file = request.files.get("image")
    crop_name = _clean_str(request.form.get("crop_name"), 80) or "Unspecified Crop"
    notes = _clean_str(request.form.get("notes"), 600)

    try:
        saved_path, public_url = save_validated_image(file, Config.SCAN_UPLOAD_FOLDER, prefix="scan")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    result = ml_service.predict(saved_path)
    db = get_db()
    crop_row = db.execute(
        "SELECT id, name FROM crop_catalog WHERE LOWER(name) = LOWER(?) OR LOWER(slug) = LOWER(?)",
        (crop_name, crop_name),
    ).fetchone()
    crop_id = crop_row["id"] if crop_row else None
    resolved_crop_name = crop_row["name"] if crop_row else crop_name

    disease_row = None
    if result["prediction_mode"] == "ml_model" and result["predicted_label"]:
        raw_label = result["predicted_label"]
        # Direct class_key match (Keras / custom models)
        disease_row = db.execute(
            "SELECT * FROM diseases WHERE class_key = ?", (raw_label,)
        ).fetchone()
        # Smart label alias mapping for PlantVillage ONNX human-readable labels
        if not disease_row:
            alias_map = {
                "Tomato with Early Blight": "Tomato___Early_blight",
                "Tomato with Late Blight": "Tomato___Late_blight",
                "Tomato Yellow Leaf Curl Virus": "Tomato___Leaf_Curl_Virus",
                "Healthy Tomato Plant": "Tomato___Healthy",
                "Potato with Late Blight": "Potato___Late_blight",
                "Healthy Potato Plant": "Potato___Healthy",
                "Corn (Maize) with Common Rust": "Maize___Common_Rust",
            }
            mapped_key = alias_map.get(raw_label)
            if mapped_key:
                disease_row = db.execute(
                    "SELECT * FROM diseases WHERE class_key = ?", (mapped_key,)
                ).fetchone()

    if result["prediction_mode"] == "ml_model":
        if disease_row:
            disease_name = disease_row["name"]
            is_healthy = int(disease_row["is_healthy"])
            symptoms = disease_row["symptoms"]
            causes = disease_row["causes"]
            management = disease_row["management"]
            prevention = disease_row["prevention"]
            disease_id = disease_row["id"]
        else:
            raw_label = result["predicted_label"]
            disease_name = raw_label.replace("___", " — ").replace("_", " ")
            is_healthy = 1 if "healthy" in raw_label.lower() else 0
            if is_healthy:
                symptoms = "No visible disease lesions detected by the model. Leaf displays balanced healthy structure."
                causes = "Good nutrition, balanced watering, and clean canopy airflow."
                management = "Continue routine weekly leaf scouting, especially after rainfall or humid mornings."
                prevention = "Maintain early-morning drip irrigation, clean pruning tools, and healthy soil mulch."
            else:
                symptoms = f"Model identified visual patterns consistent with {disease_name}. Inspect leaf surfaces and undersides closely for spots, halos, or mold."
                causes = "Matched directly from the MobileNetV2 PlantVillage classifier output. Confirm pathogen presence locally."
                management = "Isolate heavily affected leaves to improve airflow, record progress in your Crop Health Diary, and consult a local agronomist / KVK before targeted spraying."
                prevention = "Use certified disease-free seed, practice crop rotation, avoid overhead irrigation, and remove infected crop debris."
            disease_id = None
    else:
        # Honest demo mode: no fabricated disease or confidence score!
        disease_id = None
        disease_name = "Analysis Pending Trained Model (Demo Mode)"
        is_healthy = 0
        symptoms = (
            "No disease label was generated because the trained TensorFlow/Keras model file "
            "(ml/model/anna_model.keras) is not currently deployed on this server. "
            "Review the real OpenCV/Pillow image quality checks below or browse the Disease Explorer for manual symptom matching."
        )
        causes = "ML model runtime or trained weights unavailable — ANNA strictly avoids fabricating predictions."
        management = (
            "1. Compare your leaf photo visually against reference entries in the Disease Explorer.\n"
            "2. Post the image to the ANNA Community or Ask ANNA for symptom-based guidance.\n"
            "3. Place your trained Keras model into ml/model/anna_model.keras and restart Flask to enable live AI classification."
        )
        prevention = "Continue capturing clear, well-lit morning leaf photos and tracking crop blocks in your Crop Health Diary."

    user = get_current_user()
    now = utc_now_iso()
    cur = db.execute(
        """INSERT INTO scans
           (user_id, crop_id, disease_id, crop_name, predicted_label, disease_name,
            is_healthy, confidence, low_confidence_warning, prediction_mode, status_message,
            image_path, image_metrics_json, symptoms, causes, management, prevention, notes, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            user["id"] if user else None,
            crop_id,
            disease_id,
            resolved_crop_name,
            result["predicted_label"],
            disease_name,
            is_healthy,
            result["confidence"],
            1 if result["low_confidence_warning"] else 0,
            result["prediction_mode"],
            result["status_message"],
            public_url,
            json.dumps(result["image_metrics"]),
            symptoms,
            causes,
            management,
            prevention,
            notes,
            now,
        ),
    )
    db.commit()
    scan_id = cur.lastrowid

    return jsonify({
        "scan_id": scan_id,
        "report_url": f"/report/{scan_id}",
        "pdf_url": f"/api/scans/{scan_id}/pdf",
        "crop_name": resolved_crop_name,
        "disease_name": disease_name,
        "is_healthy": bool(is_healthy),
        "predicted_label": result["predicted_label"],
        "confidence": result["confidence"],
        "top_predictions": result["top_predictions"],
        "low_confidence_warning": result["low_confidence_warning"],
        "prediction_mode": result["prediction_mode"],
        "status_message": result["status_message"],
        "image_path": public_url,
        "image_metrics": result["image_metrics"],
        "symptoms": symptoms,
        "causes": causes,
        "management": management,
        "prevention": prevention,
        "created_at": now,
    }), 201


@api_bp.route("/scans")
@login_required
def list_scans():
    user = get_current_user()
    db = get_db()
    if user["role"] == "admin" and request.args.get("scope") == "all":
        rows = db.execute("SELECT * FROM scans ORDER BY id DESC LIMIT 100").fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM scans WHERE user_id = ? ORDER BY id DESC LIMIT 100",
            (user["id"],),
        ).fetchall()
    return jsonify({"scans": [dict(r) for r in rows]})


@api_bp.route("/scans/<int:scan_id>/pdf")
def download_scan_pdf(scan_id: int):
    db = get_db()
    row = db.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
    if not row:
        return jsonify({"error": "Scan report not found."}), 404
    pdf_buffer = generate_scan_pdf(dict(row))
    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"ANNA-Crop-Health-Report-{scan_id:04d}.pdf",
    )


# ---------------------------------------------------------------------------
# 3. Ask ANNA Chatbot
# ---------------------------------------------------------------------------
@api_bp.route("/ask/suggestions")
def ask_suggestions():
    lang = "kn" if request.args.get("lang") == "kn" else "en"
    return jsonify({"suggestions": SUGGESTED_QUESTIONS[lang], "lang": lang})


@api_bp.route("/ask/history")
def ask_history():
    user = get_current_user()
    token = session.get("chat_token")
    db = get_db()
    if user:
        rows = db.execute(
            "SELECT role, language, message, created_at FROM chat_history WHERE user_id = ? ORDER BY id ASC LIMIT 50",
            (user["id"],),
        ).fetchall()
    elif token:
        rows = db.execute(
            "SELECT role, language, message, created_at FROM chat_history WHERE session_token = ? ORDER BY id ASC LIMIT 50",
            (token,),
        ).fetchall()
    else:
        rows = []
    return jsonify({"history": [dict(r) for r in rows]})


@api_bp.route("/ask", methods=["POST"])
def ask_anna():
    data = request.get_json(silent=True) or {}
    message = _clean_str(data.get("message"), 1000)
    lang = "kn" if data.get("lang") == "kn" else "en"
    if not message:
        return jsonify({"error": "Please enter or speak a question."}), 400

    token = session.get("chat_token") or uuid.uuid4().hex
    session["chat_token"] = token
    user = get_current_user()
    now = utc_now_iso()

    answer = answer_question(message, lang=lang)
    db = get_db()
    db.execute(
        "INSERT INTO chat_history (user_id, session_token, role, language, message, created_at) VALUES (?, ?, 'user', ?, ?, ?)",
        (user["id"] if user else None, token, lang, message, now),
    )
    db.execute(
        "INSERT INTO chat_history (user_id, session_token, role, language, message, created_at) VALUES (?, ?, 'assistant', ?, ?, ?)",
        (user["id"] if user else None, token, lang, answer["reply"], now),
    )
    db.commit()
    return jsonify(answer)


@api_bp.route("/ask/clear", methods=["POST"])
def ask_clear():
    user = get_current_user()
    token = session.get("chat_token")
    db = get_db()
    if user:
        db.execute("DELETE FROM chat_history WHERE user_id = ?", (user["id"],))
    elif token:
        db.execute("DELETE FROM chat_history WHERE session_token = ?", (token,))
    db.commit()
    return jsonify({"message": "Conversation cleared."})


# ---------------------------------------------------------------------------
# 4. Crop Health Diary
# ---------------------------------------------------------------------------
@api_bp.route("/crops", methods=["GET"])
@login_required
def list_farmer_crops():
    user = get_current_user()
    db = get_db()
    rows = db.execute(
        """SELECT fc.*,
                  (SELECT COUNT(*) FROM diary_entries de WHERE de.farmer_crop_id = fc.id) AS entry_count
           FROM farmer_crops fc
           WHERE fc.user_id = ?
           ORDER BY fc.id DESC""",
        (user["id"],),
    ).fetchall()
    return jsonify({"crops": [dict(r) for r in rows]})


@api_bp.route("/crops", methods=["POST"])
@login_required
def add_farmer_crop():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    nickname = _clean_str(data.get("nickname"), 120)
    crop_type = _clean_str(data.get("crop_type"), 80)
    variety = _clean_str(data.get("variety"), 80)
    plot_name = _clean_str(data.get("plot_name"), 80)
    planted_date = _clean_str(data.get("planted_date"), 20)
    notes = _clean_str(data.get("notes"), 600)
    health_status = data.get("health_status", "Monitoring")
    if health_status not in ("Healthy", "Monitoring", "At Risk", "Recovering"):
        health_status = "Monitoring"
    try:
        area_acres = max(0.0, float(data.get("area_acres") or 0))
    except (ValueError, TypeError):
        area_acres = 0.0

    if not nickname or not crop_type:
        return jsonify({"error": "Crop nickname and crop type are required."}), 400

    db = get_db()
    cat = db.execute("SELECT id FROM crop_catalog WHERE LOWER(name) = LOWER(?)", (crop_type,)).fetchone()
    now = utc_now_iso()
    cur = db.execute(
        """INSERT INTO farmer_crops
           (user_id, crop_catalog_id, nickname, crop_type, variety, plot_name, planted_date, area_acres, health_status, notes, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user["id"], cat["id"] if cat else None, nickname, crop_type, variety, plot_name, planted_date, area_acres, health_status, notes, now),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid, "message": "Crop registered in your diary."}), 201


@api_bp.route("/crops/<int:crop_id>", methods=["DELETE"])
@login_required
def delete_farmer_crop(crop_id: int):
    user = get_current_user()
    db = get_db()
    row = db.execute("SELECT id FROM farmer_crops WHERE id = ? AND user_id = ?", (crop_id, user["id"])).fetchone()
    if not row:
        return jsonify({"error": "Crop not found."}), 404
    db.execute("DELETE FROM farmer_crops WHERE id = ?", (crop_id,))
    db.commit()
    return jsonify({"message": "Crop removed."})


@api_bp.route("/diary", methods=["GET"])
@login_required
def list_diary_entries():
    user = get_current_user()
    crop_id = request.args.get("crop_id")
    db = get_db()
    if crop_id:
        rows = db.execute(
            """SELECT de.*, fc.nickname AS crop_nickname, fc.crop_type
               FROM diary_entries de
               JOIN farmer_crops fc ON fc.id = de.farmer_crop_id
               WHERE de.user_id = ? AND de.farmer_crop_id = ?
               ORDER BY de.observed_at DESC, de.id DESC""",
            (user["id"], crop_id),
        ).fetchall()
    else:
        rows = db.execute(
            """SELECT de.*, fc.nickname AS crop_nickname, fc.crop_type
               FROM diary_entries de
               JOIN farmer_crops fc ON fc.id = de.farmer_crop_id
               WHERE de.user_id = ?
               ORDER BY de.observed_at DESC, de.id DESC""",
            (user["id"],),
        ).fetchall()
    return jsonify({"entries": [dict(r) for r in rows]})


@api_bp.route("/diary", methods=["POST"])
@login_required
def add_diary_entry():
    user = get_current_user()
    farmer_crop_id = request.form.get("farmer_crop_id")
    title = _clean_str(request.form.get("title"), 140)
    observation = _clean_str(request.form.get("observation"), 1200)
    stage = _clean_str(request.form.get("stage"), 60) or "Vegetative"
    condition_tag = _clean_str(request.form.get("condition_tag"), 40) or "Observation"
    observed_at = _clean_str(request.form.get("observed_at"), 20) or datetime.now().strftime("%Y-%m-%d")

    if not farmer_crop_id or not title or not observation:
        return jsonify({"error": "Select a crop and enter both a title and observation notes."}), 400

    db = get_db()
    crop = db.execute(
        "SELECT id FROM farmer_crops WHERE id = ? AND user_id = ?", (farmer_crop_id, user["id"])
    ).fetchone()
    if not crop:
        return jsonify({"error": "Selected crop does not belong to your account."}), 404

    image_url = ""
    file = request.files.get("image")
    if file and file.filename:
        try:
            _, image_url = save_validated_image(file, Config.DIARY_UPLOAD_FOLDER, prefix="diary")
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    cur = db.execute(
        """INSERT INTO diary_entries
           (user_id, farmer_crop_id, title, observation, stage, condition_tag, image_path, observed_at, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user["id"], crop["id"], title, observation, stage, condition_tag, image_url, observed_at, utc_now_iso()),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid, "image_path": image_url, "message": "Diary observation saved."}), 201


@api_bp.route("/diary/<int:entry_id>", methods=["DELETE"])
@login_required
def delete_diary_entry(entry_id: int):
    user = get_current_user()
    db = get_db()
    row = db.execute("SELECT id FROM diary_entries WHERE id = ? AND user_id = ?", (entry_id, user["id"])).fetchone()
    if not row:
        return jsonify({"error": "Entry not found."}), 404
    db.execute("DELETE FROM diary_entries WHERE id = ?", (entry_id,))
    db.commit()
    return jsonify({"message": "Entry deleted."})


# ---------------------------------------------------------------------------
# 5. Disease Explorer
# ---------------------------------------------------------------------------
@api_bp.route("/explorer/diseases")
def explorer_diseases():
    crop_slug = _clean_str(request.args.get("crop"), 60).lower()
    search = _clean_str(request.args.get("q"), 100).lower()
    severity = _clean_str(request.args.get("severity"), 30)

    db = get_db()
    query = """SELECT d.*, c.name AS crop_name, c.name_kn AS crop_name_kn, c.slug AS crop_slug
               FROM diseases d
               JOIN crop_catalog c ON c.id = d.crop_id
               WHERE 1=1"""
    params = []
    if crop_slug and crop_slug != "all":
        query += " AND LOWER(c.slug) = ?"
        params.append(crop_slug)
    if severity and severity != "all":
        query += " AND d.severity = ?"
        params.append(severity)
    if search:
        like = f"%{search}%"
        query += " AND (LOWER(d.name) LIKE ? OR LOWER(d.symptoms) LIKE ? OR LOWER(d.pathogen_type) LIKE ? OR LOWER(c.name) LIKE ?)"
        params.extend([like, like, like, like])
    query += " ORDER BY d.is_healthy ASC, c.name ASC, d.name ASC"
    rows = db.execute(query, params).fetchall()
    return jsonify({"diseases": [dict(r) for r in rows]})


# ---------------------------------------------------------------------------
# 6. Smart Weather
# ---------------------------------------------------------------------------
@api_bp.route("/weather")
def weather_api():
    city = request.args.get("city")
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    return jsonify(fetch_weather(city=city, lat=lat, lon=lon))


# ---------------------------------------------------------------------------
# 7. Crop Care Planner
# ---------------------------------------------------------------------------
@api_bp.route("/planner", methods=["GET"])
@login_required
def list_planner():
    user = get_current_user()
    db = get_db()
    tasks = [
        dict(r)
        for r in db.execute(
            """SELECT pt.*, fc.nickname AS crop_nickname
               FROM planner_tasks pt
               LEFT JOIN farmer_crops fc ON fc.id = pt.farmer_crop_id
               WHERE pt.user_id = ?
               ORDER BY pt.is_completed ASC, pt.due_date ASC, pt.id DESC""",
            (user["id"],),
        ).fetchall()
    ]
    tips = [
        dict(r)
        for r in db.execute("SELECT * FROM farming_tips WHERE is_active = 1 ORDER BY id ASC").fetchall()
    ]
    return jsonify({"tasks": tasks, "tips": tips})


@api_bp.route("/planner", methods=["POST"])
@login_required
def add_planner_task():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    title = _clean_str(data.get("title"), 150)
    category = data.get("category", "Inspection")
    if category not in ("Watering", "Inspection", "Nutrition", "Treatment", "Harvest", "General"):
        category = "General"
    priority = data.get("priority", "Medium")
    if priority not in ("Low", "Medium", "High"):
        priority = "Medium"
    due_date = _clean_str(data.get("due_date"), 20) or datetime.now().strftime("%Y-%m-%d")
    description = _clean_str(data.get("description"), 500)
    recurrence = _clean_str(data.get("recurrence"), 40) or "Once"
    farmer_crop_id = data.get("farmer_crop_id") or None

    if not title:
        return jsonify({"error": "Task title is required."}), 400

    db = get_db()
    if farmer_crop_id:
        own = db.execute("SELECT id FROM farmer_crops WHERE id = ? AND user_id = ?", (farmer_crop_id, user["id"])).fetchone()
        if not own:
            farmer_crop_id = None

    cur = db.execute(
        """INSERT INTO planner_tasks
           (user_id, farmer_crop_id, title, category, description, due_date, priority, recurrence, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user["id"], farmer_crop_id, title, category, description, due_date, priority, recurrence, utc_now_iso()),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid, "message": "Reminder added."}), 201


@api_bp.route("/planner/<int:task_id>/toggle", methods=["PATCH"])
@login_required
def toggle_planner_task(task_id: int):
    user = get_current_user()
    db = get_db()
    row = db.execute("SELECT id, is_completed FROM planner_tasks WHERE id = ? AND user_id = ?", (task_id, user["id"])).fetchone()
    if not row:
        return jsonify({"error": "Task not found."}), 404
    new_val = 0 if row["is_completed"] else 1
    completed_at = utc_now_iso() if new_val else None
    db.execute(
        "UPDATE planner_tasks SET is_completed = ?, completed_at = ? WHERE id = ?",
        (new_val, completed_at, task_id),
    )
    db.commit()
    return jsonify({"is_completed": bool(new_val)})


@api_bp.route("/planner/<int:task_id>", methods=["DELETE"])
@login_required
def delete_planner_task(task_id: int):
    user = get_current_user()
    db = get_db()
    row = db.execute("SELECT id FROM planner_tasks WHERE id = ? AND user_id = ?", (task_id, user["id"])).fetchone()
    if not row:
        return jsonify({"error": "Task not found."}), 404
    db.execute("DELETE FROM planner_tasks WHERE id = ?", (task_id,))
    db.commit()
    return jsonify({"message": "Task deleted."})


# ---------------------------------------------------------------------------
# 8. ANNA Community
# ---------------------------------------------------------------------------
@api_bp.route("/community/posts", methods=["GET"])
def list_community_posts():
    crop_tag = _clean_str(request.args.get("crop"), 60)
    post_type = _clean_str(request.args.get("type"), 30)
    user = get_current_user()
    db = get_db()

    query = """SELECT p.*, u.full_name AS author_name, u.location AS author_location, u.role AS author_role
               FROM community_posts p
               JOIN users u ON u.id = p.user_id
               WHERE p.status = 'Published'"""
    params = []
    if crop_tag and crop_tag != "all":
        query += " AND p.crop_tag = ?"
        params.append(crop_tag)
    if post_type and post_type != "all":
        query += " AND p.post_type = ?"
        params.append(post_type)
    query += " ORDER BY p.id DESC LIMIT 60"

    posts = []
    for r in db.execute(query, params).fetchall():
        post = dict(r)
        replies = [
            dict(rep)
            for rep in db.execute(
                """SELECT cr.*, u.full_name AS author_name, u.role AS author_role
                   FROM community_replies cr
                   JOIN users u ON u.id = cr.user_id
                   WHERE cr.post_id = ?
                   ORDER BY cr.id ASC""",
                (post["id"],),
            ).fetchall()
        ]
        post["replies"] = replies
        post["liked_by_me"] = False
        if user:
            like = db.execute(
                "SELECT 1 FROM community_likes WHERE post_id = ? AND user_id = ?",
                (post["id"], user["id"]),
            ).fetchone()
            post["liked_by_me"] = bool(like)
        posts.append(post)
    return jsonify({"posts": posts})


@api_bp.route("/community/posts", methods=["POST"])
@login_required
def create_community_post():
    user = get_current_user()
    title = _clean_str(request.form.get("title"), 160)
    body = _clean_str(request.form.get("body"), 2000)
    crop_tag = _clean_str(request.form.get("crop_tag"), 60) or "General"
    post_type = request.form.get("post_type", "Question")
    if post_type not in ("Question", "Observation", "Tip", "Success"):
        post_type = "Question"

    if len(title) < 5 or len(body) < 10:
        return jsonify({"error": "Please include a descriptive title and details (at least 10 characters)."}), 400

    image_url = ""
    file = request.files.get("image")
    if file and file.filename:
        try:
            _, image_url = save_validated_image(file, Config.COMMUNITY_UPLOAD_FOLDER, prefix="comm")
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    db = get_db()
    cur = db.execute(
        """INSERT INTO community_posts (user_id, title, body, crop_tag, post_type, image_path, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (user["id"], title, body, crop_tag, post_type, image_url, utc_now_iso()),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid, "message": "Discussion posted to ANNA Community."}), 201


@api_bp.route("/community/posts/<int:post_id>/reply", methods=["POST"])
@login_required
def reply_community_post(post_id: int):
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    body = _clean_str(data.get("body"), 1200)
    if len(body) < 2:
        return jsonify({"error": "Reply cannot be empty."}), 400

    db = get_db()
    if not db.execute("SELECT id FROM community_posts WHERE id = ? AND status = 'Published'", (post_id,)).fetchone():
        return jsonify({"error": "Post not found."}), 404

    db.execute(
        "INSERT INTO community_replies (post_id, user_id, body, created_at) VALUES (?, ?, ?, ?)",
        (post_id, user["id"], body, utc_now_iso()),
    )
    db.commit()
    return jsonify({"message": "Reply added."}), 201


@api_bp.route("/community/posts/<int:post_id>/like", methods=["POST"])
@login_required
def like_community_post(post_id: int):
    user = get_current_user()
    db = get_db()
    exists = db.execute(
        "SELECT 1 FROM community_likes WHERE post_id = ? AND user_id = ?",
        (post_id, user["id"]),
    ).fetchone()
    if exists:
        db.execute("DELETE FROM community_likes WHERE post_id = ? AND user_id = ?", (post_id, user["id"]))
        db.execute("UPDATE community_posts SET likes_count = MAX(0, likes_count - 1) WHERE id = ?", (post_id,))
        liked = False
    else:
        db.execute("INSERT INTO community_likes (post_id, user_id) VALUES (?, ?)", (post_id, user["id"]))
        db.execute("UPDATE community_posts SET likes_count = likes_count + 1 WHERE id = ?", (post_id,))
        liked = True
    db.commit()
    count = db.execute("SELECT likes_count FROM community_posts WHERE id = ?", (post_id,)).fetchone()[0]
    return jsonify({"liked": liked, "likes_count": count})


# ---------------------------------------------------------------------------
# Feedback (Public or authenticated)
# ---------------------------------------------------------------------------
@api_bp.route("/feedback", methods=["POST"])
def submit_feedback():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    message = _clean_str(data.get("message"), 1200)
    category = _clean_str(data.get("category"), 60) or "General"
    name = _clean_str(data.get("name"), 120) or (user["full_name"] if user else "Guest")
    email = _clean_str(data.get("email"), 160) or (user["email"] if user else "")
    try:
        rating = min(5, max(1, int(data.get("rating") or 5)))
    except (ValueError, TypeError):
        rating = 5

    if len(message) < 5:
        return jsonify({"error": "Please enter a brief feedback message."}), 400

    db = get_db()
    db.execute(
        """INSERT INTO feedback (user_id, name, email, category, rating, message, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, 'New', ?)""",
        (user["id"] if user else None, name, email, category, rating, message, utc_now_iso()),
    )
    db.commit()
    return jsonify({"message": "Thank you! Your feedback has been saved."}), 201


# ---------------------------------------------------------------------------
# 9. Farmer Dashboard Analytics
# ---------------------------------------------------------------------------
@api_bp.route("/dashboard/farmer")
@login_required
def farmer_dashboard_data():
    user = get_current_user()
    db = get_db()
    uid = user["id"]

    total_crops = db.execute("SELECT COUNT(*) FROM farmer_crops WHERE user_id = ?", (uid,)).fetchone()[0]
    total_scans = db.execute("SELECT COUNT(*) FROM scans WHERE user_id = ?", (uid,)).fetchone()[0]
    healthy_scans = db.execute(
        "SELECT COUNT(*) FROM scans WHERE user_id = ? AND prediction_mode = 'ml_model' AND is_healthy = 1", (uid,)
    ).fetchone()[0]
    disease_scans = db.execute(
        "SELECT COUNT(*) FROM scans WHERE user_id = ? AND prediction_mode = 'ml_model' AND is_healthy = 0", (uid,)
    ).fetchone()[0]
    demo_scans = db.execute(
        "SELECT COUNT(*) FROM scans WHERE user_id = ? AND prediction_mode = 'demo_unavailable'", (uid,)
    ).fetchone()[0]
    pending_tasks = db.execute(
        "SELECT COUNT(*) FROM planner_tasks WHERE user_id = ? AND is_completed = 0", (uid,)
    ).fetchone()[0]

    recent_scans = [
        dict(r)
        for r in db.execute(
            "SELECT id, crop_name, disease_name, confidence, prediction_mode, is_healthy, image_path, created_at FROM scans WHERE user_id = ? ORDER BY id DESC LIMIT 6",
            (uid,),
        ).fetchall()
    ]
    recent_diary = [
        dict(r)
        for r in db.execute(
            """SELECT de.id, de.title, de.condition_tag, de.observed_at, fc.nickname AS crop_nickname
               FROM diary_entries de JOIN farmer_crops fc ON fc.id = de.farmer_crop_id
               WHERE de.user_id = ? ORDER BY de.observed_at DESC, de.id DESC LIMIT 5""",
            (uid,),
        ).fetchall()
    ]
    crop_status_rows = [
        dict(r)
        for r in db.execute(
            "SELECT health_status AS label, COUNT(*) AS count FROM farmer_crops WHERE user_id = ? GROUP BY health_status",
            (uid,),
        ).fetchall()
    ]
    crop_type_rows = [
        dict(r)
        for r in db.execute(
            "SELECT crop_type AS label, COUNT(*) AS count FROM farmer_crops WHERE user_id = ? GROUP BY crop_type",
            (uid,),
        ).fetchall()
    ]
    scan_trend_rows = [
        dict(r)
        for r in db.execute(
            """SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS count
               FROM scans WHERE user_id = ?
               GROUP BY substr(created_at, 1, 10)
               ORDER BY day ASC LIMIT 14""",
            (uid,),
        ).fetchall()
    ]

    return jsonify({
        "summary": {
            "total_crops": total_crops,
            "total_scans": total_scans,
            "healthy_scans": healthy_scans,
            "disease_scans": disease_scans,
            "demo_scans": demo_scans,
            "pending_tasks": pending_tasks,
        },
        "recent_scans": recent_scans,
        "recent_diary": recent_diary,
        "charts": {
            "crop_status": crop_status_rows,
            "crop_types": crop_type_rows,
            "scan_trend": scan_trend_rows,
            "scan_breakdown": {
                "healthy": healthy_scans,
                "disease": disease_scans,
                "demo": demo_scans,
            },
        },
        "ml_status": ml_service.status(),
    })


# ---------------------------------------------------------------------------
# 10. Admin Dashboard API
# ---------------------------------------------------------------------------
@api_bp.route("/admin/overview")
@admin_required
def admin_overview():
    db = get_db()
    return jsonify({
        "stats": {
            "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "crops": db.execute("SELECT COUNT(*) FROM crop_catalog").fetchone()[0],
            "diseases": db.execute("SELECT COUNT(*) FROM diseases").fetchone()[0],
            "scans": db.execute("SELECT COUNT(*) FROM scans").fetchone()[0],
            "posts": db.execute("SELECT COUNT(*) FROM community_posts").fetchone()[0],
            "feedback": db.execute("SELECT COUNT(*) FROM feedback").fetchone()[0],
        },
        "users": [
            dict(r)
            for r in db.execute(
                "SELECT id, full_name, email, role, location, preferred_lang, is_active, created_at FROM users ORDER BY id DESC"
            ).fetchall()
        ],
        "crops": [dict(r) for r in db.execute("SELECT * FROM crop_catalog ORDER BY name ASC").fetchall()],
        "diseases": [
            dict(r)
            for r in db.execute(
                """SELECT d.*, c.name AS crop_name
                   FROM diseases d JOIN crop_catalog c ON c.id = d.crop_id
                   ORDER BY d.id DESC"""
            ).fetchall()
        ],
        "scans": [
            dict(r)
            for r in db.execute(
                """SELECT s.*, u.full_name AS user_name
                   FROM scans s LEFT JOIN users u ON u.id = s.user_id
                   ORDER BY s.id DESC LIMIT 60"""
            ).fetchall()
        ],
        "feedback": [dict(r) for r in db.execute("SELECT * FROM feedback ORDER BY id DESC LIMIT 60").fetchall()],
        "posts": [
            dict(r)
            for r in db.execute(
                """SELECT p.*, u.full_name AS author_name
                   FROM community_posts p JOIN users u ON u.id = p.user_id
                   ORDER BY p.id DESC LIMIT 60"""
            ).fetchall()
        ],
        "charts": {
            "scans_by_crop": [
                dict(r)
                for r in db.execute(
                    "SELECT crop_name AS label, COUNT(*) AS count FROM scans GROUP BY crop_name ORDER BY count DESC LIMIT 8"
                ).fetchall()
            ],
            "diseases_by_severity": [
                dict(r)
                for r in db.execute(
                    "SELECT severity AS label, COUNT(*) AS count FROM diseases GROUP BY severity"
                ).fetchall()
            ],
        },
        "ml_status": ml_service.status(),
    })


@api_bp.route("/admin/users/<int:user_id>/toggle", methods=["PATCH"])
@admin_required
def admin_toggle_user(user_id: int):
    me = get_current_user()
    if user_id == me["id"]:
        return jsonify({"error": "You cannot deactivate your own admin account."}), 400
    db = get_db()
    row = db.execute("SELECT id, is_active FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        return jsonify({"error": "User not found."}), 404
    new_val = 0 if row["is_active"] else 1
    db.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_val, user_id))
    db.commit()
    return jsonify({"is_active": bool(new_val)})


@api_bp.route("/admin/crops", methods=["POST"])
@admin_required
def admin_add_crop():
    data = request.get_json(silent=True) or {}
    name = _clean_str(data.get("name"), 80)
    slug = _clean_str(data.get("slug") or name.lower().replace(" ", "-"), 80)
    name_kn = _clean_str(data.get("name_kn"), 80)
    scientific_name = _clean_str(data.get("scientific_name"), 120)
    season = _clean_str(data.get("season"), 60)
    description = _clean_str(data.get("description"), 500)
    image_url = _clean_str(data.get("image_url"), 250) or "/static/images/sample-tomato-healthy.jpg"

    if not name:
        return jsonify({"error": "Crop name is required."}), 400
    db = get_db()
    if db.execute("SELECT id FROM crop_catalog WHERE slug = ?", (slug,)).fetchone():
        return jsonify({"error": "A crop with that slug already exists."}), 409
    cur = db.execute(
        """INSERT INTO crop_catalog (slug, name, name_kn, scientific_name, season, description, image_url, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (slug, name, name_kn, scientific_name, season, description, image_url, utc_now_iso()),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid, "message": "Crop added to catalog."}), 201


@api_bp.route("/admin/diseases", methods=["POST"])
@admin_required
def admin_add_disease():
    data = request.get_json(silent=True) or {}
    crop_id = data.get("crop_id")
    name = _clean_str(data.get("name"), 120)
    class_key = _clean_str(data.get("class_key"), 120)
    name_kn = _clean_str(data.get("name_kn"), 120)
    pathogen_type = _clean_str(data.get("pathogen_type"), 100) or "Fungal"
    severity = data.get("severity", "Moderate")
    if severity not in ("None", "Low", "Moderate", "High", "Critical"):
        severity = "Moderate"
    summary = _clean_str(data.get("summary"), 500)
    symptoms = _clean_str(data.get("symptoms"), 1200)
    causes = _clean_str(data.get("causes"), 1000)
    management = _clean_str(data.get("management"), 1200)
    prevention = _clean_str(data.get("prevention"), 1200)
    is_healthy = 1 if data.get("is_healthy") else 0

    if not crop_id or not name or not class_key or not summary:
        return jsonify({"error": "Crop, name, class key, and summary are required."}), 400
    db = get_db()
    if db.execute("SELECT id FROM diseases WHERE class_key = ?", (class_key,)).fetchone():
        return jsonify({"error": "Disease class_key already exists."}), 409
    now = utc_now_iso()
    cur = db.execute(
        """INSERT INTO diseases
           (crop_id, class_key, name, name_kn, pathogen_type, severity, is_healthy, summary,
            symptoms, causes, management, prevention, image_url, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            crop_id, class_key, name, name_kn, pathogen_type, severity, is_healthy, summary,
            symptoms, causes, management, prevention, "/static/images/sample-tomato-blight.jpg", now, now,
        ),
    )
    db.commit()
    return jsonify({"id": cur.lastrowid, "message": "Disease entry created."}), 201


@api_bp.route("/admin/diseases/<int:disease_id>", methods=["DELETE"])
@admin_required
def admin_delete_disease(disease_id: int):
    db = get_db()
    db.execute("DELETE FROM diseases WHERE id = ?", (disease_id,))
    db.commit()
    return jsonify({"message": "Disease entry deleted."})


@api_bp.route("/admin/posts/<int:post_id>/status", methods=["PATCH"])
@admin_required
def admin_update_post_status(post_id: int):
    data = request.get_json(silent=True) or {}
    status = data.get("status", "Published")
    if status not in ("Published", "Flagged", "Hidden"):
        return jsonify({"error": "Invalid status."}), 400
    db = get_db()
    db.execute("UPDATE community_posts SET status = ? WHERE id = ?", (status, post_id))
    db.commit()
    return jsonify({"status": status})


@api_bp.route("/admin/feedback/<int:fb_id>/status", methods=["PATCH"])
@admin_required
def admin_update_feedback_status(fb_id: int):
    data = request.get_json(silent=True) or {}
    status = data.get("status", "Reviewed")
    if status not in ("New", "Reviewed", "Resolved"):
        return jsonify({"error": "Invalid status."}), 400
    db = get_db()
    db.execute("UPDATE feedback SET status = ? WHERE id = ?", (status, fb_id))
    db.commit()
    return jsonify({"status": status})
