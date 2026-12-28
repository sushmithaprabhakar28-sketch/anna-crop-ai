import io
import uuid
from functools import wraps
from pathlib import Path
from PIL import Image, UnidentifiedImageError
from flask import session, jsonify, redirect, url_for, request
from config import Config
from database.db import get_db


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    db = get_db()
    row = db.execute(
        "SELECT id, full_name, email, role, location, preferred_lang, farm_size, is_active, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if not row or not row["is_active"]:
        session.clear()
        return None
    return dict(row)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = get_current_user()
        if not user:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required. Please sign in to continue."}), 401
            return redirect(url_for("pages.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = get_current_user()
        if not user:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required."}), 401
            return redirect(url_for("pages.login", next=request.path))
        if user["role"] != "admin":
            if request.path.startswith("/api/"):
                return jsonify({"error": "Administrator access required."}), 403
            return redirect(url_for("pages.dashboard"))
        return view(*args, **kwargs)

    return wrapped


def allowed_extension(filename: str) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in Config.ALLOWED_EXTENSIONS


def save_validated_image(file_storage, target_folder: Path, prefix: str = "img") -> tuple[Path, str]:
    """
    Securely validates an uploaded image file:
    1. Checks filename extension allow-list
    2. Reads raw bytes and enforces size limit
    3. Verifies actual image payload using Pillow
    4. Re-encodes cleanly to strip malicious metadata / polyglots
    5. Saves under a random UUID filename (never trusts user path)
    Returns (absolute_path, public_static_url).
    """
    if file_storage is None or not file_storage.filename:
        raise ValueError("Please select an image file to upload.")

    if not allowed_extension(file_storage.filename):
        raise ValueError("Unsupported file format. Please upload a PNG, JPG, JPEG, or WEBP image.")

    if file_storage.mimetype and file_storage.mimetype not in Config.ALLOWED_MIME_TYPES:
        # Allow application/octet-stream from some cameras only if Pillow verifies it
        if file_storage.mimetype != "application/octet-stream":
            raise ValueError("Invalid image MIME type. Please upload a valid leaf photograph.")

    raw_bytes = file_storage.read()
    if not raw_bytes:
        raise ValueError("The uploaded file is empty.")
    if len(raw_bytes) > Config.MAX_CONTENT_LENGTH:
        raise ValueError("Image exceeds the 10 MB upload limit.")

    try:
        with Image.open(io.BytesIO(raw_bytes)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            if img.format not in {"PNG", "JPEG", "WEBP"}:
                raise ValueError("Unsupported decoded image format. Use PNG, JPEG, or WEBP.")
            img = img.convert("RGB")
            # Resize oversized camera captures while preserving diagnostic sharpness
            max_dim = 1600
            if max(img.size) > max_dim:
                img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

            target_folder.mkdir(parents=True, exist_ok=True)
            safe_name = f"{prefix}_{uuid.uuid4().hex}.jpg"
            dest_path = target_folder / safe_name
            img.save(dest_path, format="JPEG", quality=92, optimize=True)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("The uploaded file is not a valid readable image.") from exc

    relative_to_static = dest_path.relative_to(Config.UPLOAD_FOLDER.parent).as_posix()
    public_url = f"/static/{relative_to_static}"
    return dest_path, public_url
