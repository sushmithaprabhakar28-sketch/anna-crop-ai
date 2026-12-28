import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from flask import g
from config import Config


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'farmer' CHECK(role IN ('farmer', 'admin')),
    location TEXT DEFAULT 'Karnataka, India',
    preferred_lang TEXT NOT NULL DEFAULT 'en' CHECK(preferred_lang IN ('en', 'kn')),
    farm_size TEXT DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS crop_catalog (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    name_kn TEXT DEFAULT '',
    scientific_name TEXT DEFAULT '',
    season TEXT DEFAULT '',
    description TEXT DEFAULT '',
    image_url TEXT DEFAULT '',
    is_supported INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS diseases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    crop_id INTEGER NOT NULL,
    class_key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    name_kn TEXT DEFAULT '',
    pathogen_type TEXT DEFAULT 'Fungal',
    severity TEXT NOT NULL DEFAULT 'Moderate' CHECK(severity IN ('None', 'Low', 'Moderate', 'High', 'Critical')),
    is_healthy INTEGER NOT NULL DEFAULT 0,
    summary TEXT NOT NULL,
    symptoms TEXT NOT NULL,
    causes TEXT NOT NULL,
    management TEXT NOT NULL,
    prevention TEXT NOT NULL,
    optimal_conditions TEXT DEFAULT '',
    image_url TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (crop_id) REFERENCES crop_catalog(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    crop_id INTEGER,
    disease_id INTEGER,
    crop_name TEXT NOT NULL,
    predicted_label TEXT,
    disease_name TEXT NOT NULL,
    is_healthy INTEGER NOT NULL DEFAULT 0,
    confidence REAL,
    low_confidence_warning INTEGER NOT NULL DEFAULT 0,
    prediction_mode TEXT NOT NULL CHECK(prediction_mode IN ('ml_model', 'demo_unavailable')),
    status_message TEXT NOT NULL,
    image_path TEXT NOT NULL,
    image_metrics_json TEXT DEFAULT '{}',
    symptoms TEXT DEFAULT '',
    causes TEXT DEFAULT '',
    management TEXT DEFAULT '',
    prevention TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (crop_id) REFERENCES crop_catalog(id) ON DELETE SET NULL,
    FOREIGN KEY (disease_id) REFERENCES diseases(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS farmer_crops (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    crop_catalog_id INTEGER,
    nickname TEXT NOT NULL,
    crop_type TEXT NOT NULL,
    variety TEXT DEFAULT '',
    plot_name TEXT DEFAULT '',
    planted_date TEXT DEFAULT '',
    area_acres REAL DEFAULT 0,
    health_status TEXT NOT NULL DEFAULT 'Monitoring' CHECK(health_status IN ('Healthy', 'Monitoring', 'At Risk', 'Recovering')),
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (crop_catalog_id) REFERENCES crop_catalog(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS diary_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    farmer_crop_id INTEGER NOT NULL,
    scan_id INTEGER,
    title TEXT NOT NULL,
    observation TEXT NOT NULL,
    stage TEXT DEFAULT 'Vegetative',
    condition_tag TEXT DEFAULT 'Observation',
    image_path TEXT DEFAULT '',
    observed_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (farmer_crop_id) REFERENCES farmer_crops(id) ON DELETE CASCADE,
    FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS planner_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    farmer_crop_id INTEGER,
    title TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('Watering', 'Inspection', 'Nutrition', 'Treatment', 'Harvest', 'General')),
    description TEXT DEFAULT '',
    due_date TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'Medium' CHECK(priority IN ('Low', 'Medium', 'High')),
    recurrence TEXT DEFAULT 'Once',
    is_completed INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (farmer_crop_id) REFERENCES farmer_crops(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS farming_tips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    season TEXT DEFAULT 'All Seasons',
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS community_posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    crop_tag TEXT DEFAULT 'General',
    post_type TEXT NOT NULL DEFAULT 'Question' CHECK(post_type IN ('Question', 'Observation', 'Tip', 'Success')),
    image_path TEXT DEFAULT '',
    likes_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'Published' CHECK(status IN ('Published', 'Flagged', 'Hidden')),
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS community_replies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (post_id) REFERENCES community_posts(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS community_likes (
    post_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    PRIMARY KEY (post_id, user_id),
    FOREIGN KEY (post_id) REFERENCES community_posts(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    session_token TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
    language TEXT NOT NULL DEFAULT 'en',
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name TEXT DEFAULT '',
    email TEXT DEFAULT '',
    category TEXT NOT NULL DEFAULT 'General',
    rating INTEGER DEFAULT 5 CHECK(rating BETWEEN 1 AND 5),
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'New' CHECK(status IN ('New', 'Reviewed', 'Resolved')),
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _connect() -> sqlite3.Connection:
    Config.ensure_directories()
    conn = sqlite3.connect(str(Config.DATABASE_PATH), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = _connect()
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def standalone_db():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with standalone_db() as conn:
        conn.executescript(SCHEMA_SQL)
