from flask import Blueprint, render_template, redirect, url_for, request
from database.db import get_db
from services.security import get_current_user, login_required, admin_required
from services.ml_service import ml_service

pages_bp = Blueprint("pages", __name__)


def _common_ctx():
    return {
        "current_user": get_current_user(),
        "ml_status": ml_service.status(),
    }


@pages_bp.route("/")
def index():
    db = get_db()
    stats = {
        "crops": db.execute("SELECT COUNT(*) FROM crop_catalog WHERE is_supported = 1").fetchone()[0],
        "diseases": db.execute("SELECT COUNT(*) FROM diseases WHERE is_healthy = 0").fetchone()[0],
        "scans": db.execute("SELECT COUNT(*) FROM scans").fetchone()[0],
        "farmers": db.execute("SELECT COUNT(*) FROM users WHERE role = 'farmer'").fetchone()[0],
        "community_posts": db.execute("SELECT COUNT(*) FROM community_posts WHERE status = 'Published'").fetchone()[0],
    }
    crops = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM crop_catalog WHERE is_supported = 1 ORDER BY id LIMIT 6"
        ).fetchall()
    ]
    featured_diseases = [
        dict(r)
        for r in db.execute(
            """SELECT d.id, d.name, d.severity, d.pathogen_type, d.summary, d.image_url, c.name AS crop_name
               FROM diseases d JOIN crop_catalog c ON c.id = d.crop_id
               WHERE d.is_healthy = 0 ORDER BY d.id LIMIT 4"""
        ).fetchall()
    ]
    return render_template(
        "index.html",
        stats=stats,
        crops=crops,
        featured_diseases=featured_diseases,
        **_common_ctx(),
    )


@pages_bp.route("/scanner")
def scanner():
    db = get_db()
    crops = [dict(r) for r in db.execute("SELECT id, name, slug FROM crop_catalog ORDER BY name").fetchall()]
    recent_scans = [
        dict(r)
        for r in db.execute(
            "SELECT id, crop_name, disease_name, confidence, prediction_mode, is_healthy, image_path, created_at FROM scans ORDER BY id DESC LIMIT 4"
        ).fetchall()
    ]
    return render_template("scanner.html", crops=crops, recent_scans=recent_scans, **_common_ctx())


@pages_bp.route("/report/<int:scan_id>")
def report(scan_id: int):
    db = get_db()
    row = db.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
    if not row:
        return render_template("error.html", code=404, message="Crop health report not found.", **_common_ctx()), 404
    scan = dict(row)
    import json
    try:
        scan["metrics"] = json.loads(scan.get("image_metrics_json") or "{}")
    except json.JSONDecodeError:
        scan["metrics"] = {}
    return render_template("report.html", scan=scan, **_common_ctx())


@pages_bp.route("/ask")
def ask():
    return render_template("ask.html", **_common_ctx())


@pages_bp.route("/diary")
@login_required
def diary():
    db = get_db()
    crops = [dict(r) for r in db.execute("SELECT id, name FROM crop_catalog ORDER BY name").fetchall()]
    return render_template("diary.html", catalog_crops=crops, **_common_ctx())


@pages_bp.route("/explorer")
def explorer():
    db = get_db()
    crops = [dict(r) for r in db.execute("SELECT * FROM crop_catalog ORDER BY name").fetchall()]
    selected_crop = request.args.get("crop", "all")
    return render_template("explorer.html", crops=crops, selected_crop=selected_crop, **_common_ctx())


@pages_bp.route("/weather")
def weather():
    return render_template("weather.html", **_common_ctx())


@pages_bp.route("/planner")
@login_required
def planner():
    return render_template("planner.html", **_common_ctx())


@pages_bp.route("/community")
def community():
    db = get_db()
    crops = [dict(r) for r in db.execute("SELECT name FROM crop_catalog ORDER BY name").fetchall()]
    return render_template("community.html", crop_options=[r["name"] for r in crops], **_common_ctx())


@pages_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", **_common_ctx())


@pages_bp.route("/admin")
@admin_required
def admin():
    return render_template("admin.html", **_common_ctx())


@pages_bp.route("/login")
def login():
    if get_current_user():
        return redirect(url_for("pages.dashboard"))
    return render_template("auth.html", mode="login", next_url=request.args.get("next", "/dashboard"), **_common_ctx())


@pages_bp.route("/register")
def register():
    if get_current_user():
        return redirect(url_for("pages.dashboard"))
    return render_template("auth.html", mode="register", next_url=request.args.get("next", "/dashboard"), **_common_ctx())
