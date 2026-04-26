"""
database/db.py
--------------
SQLite database layer for ExamGap AI.
Handles schema creation, inserts, and queries.
"""

import json
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

from config.settings import DATABASE_PATH
from utils.logger import get_logger

logger = get_logger(__name__)


# ── Connection helper ─────────────────────────────────────────

def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row_factory for dict-like rows."""
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")  # Better concurrency
    return conn


# ── Schema creation ───────────────────────────────────────────

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS students (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS test_attempts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id      INTEGER NOT NULL,
    subject         TEXT    NOT NULL,
    exam_name       TEXT    NOT NULL,
    learning_goal   TEXT,
    attempted_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    total_score     REAL,
    max_score       REAL,
    FOREIGN KEY (student_id) REFERENCES students(id)
);

CREATE TABLE IF NOT EXISTS uploaded_files (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id      INTEGER NOT NULL,
    file_type       TEXT    NOT NULL,  -- 'csv' | 'image' | 'pdf'
    file_path       TEXT    NOT NULL,
    uploaded_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (attempt_id) REFERENCES test_attempts(id)
);

CREATE TABLE IF NOT EXISTS extracted_content (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id      INTEGER NOT NULL,
    source          TEXT    NOT NULL,  -- 'csv' | 'ocr' | 'pdf'
    raw_text        TEXT,
    structured_json TEXT,
    extracted_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (attempt_id) REFERENCES test_attempts(id)
);

CREATE TABLE IF NOT EXISTS concept_analysis (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id      INTEGER NOT NULL,
    concept         TEXT    NOT NULL,
    score           REAL,
    mastery_level   TEXT,   -- 'strong' | 'moderate' | 'weak'
    feedback        TEXT,
    is_recoverable  INTEGER DEFAULT 0,  -- 0=false, 1=true
    recovery_reason TEXT,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (attempt_id) REFERENCES test_attempts(id)
);

CREATE TABLE IF NOT EXISTS study_plans (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id      INTEGER NOT NULL,
    plan_json       TEXT    NOT NULL,
    duration_days   INTEGER,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (attempt_id) REFERENCES test_attempts(id)
);

CREATE TABLE IF NOT EXISTS progress_snapshots (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id      INTEGER NOT NULL,
    subject         TEXT    NOT NULL,
    snapshot_json   TEXT    NOT NULL,
    snapped_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (student_id) REFERENCES students(id)
);
"""


def init_db() -> None:
    """Create all tables if they don't already exist."""
    try:
        conn = get_connection()
        conn.executescript(CREATE_TABLES_SQL)
        conn.commit()
        conn.close()
        logger.info("Database initialised at %s", DATABASE_PATH)
    except Exception as exc:
        logger.error("DB init failed: %s", exc)
        raise


# ── Student helpers ───────────────────────────────────────────

def upsert_student(name: str) -> int:
    """Return existing student id or create a new record."""
    conn = get_connection()
    row = conn.execute("SELECT id FROM students WHERE name = ?", (name,)).fetchone()
    if row:
        conn.close()
        return row["id"]
    cur = conn.execute("INSERT INTO students (name) VALUES (?)", (name,))
    conn.commit()
    sid = cur.lastrowid
    conn.close()
    logger.info("New student created: id=%s name=%s", sid, name)
    return sid


def get_student_by_name(name: str) -> Optional[Dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM students WHERE name = ?", (name,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ── Test attempt helpers ──────────────────────────────────────

def create_test_attempt(
    student_id: int,
    subject: str,
    exam_name: str,
    learning_goal: str = "",
    total_score: float = 0.0,
    max_score: float = 100.0,
) -> int:
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO test_attempts
           (student_id, subject, exam_name, learning_goal, total_score, max_score)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (student_id, subject, exam_name, learning_goal, total_score, max_score),
    )
    conn.commit()
    attempt_id = cur.lastrowid
    conn.close()
    logger.info("Test attempt created: id=%s student_id=%s", attempt_id, student_id)
    return attempt_id


def get_student_attempts(student_id: int) -> List[Dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM test_attempts WHERE student_id = ? ORDER BY attempted_at DESC",
        (student_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Extracted content ─────────────────────────────────────────

def save_extracted_content(
    attempt_id: int, source: str, raw_text: str, structured: Dict
) -> None:
    conn = get_connection()
    conn.execute(
        """INSERT INTO extracted_content (attempt_id, source, raw_text, structured_json)
           VALUES (?, ?, ?, ?)""",
        (attempt_id, source, raw_text, json.dumps(structured)),
    )
    conn.commit()
    conn.close()
    logger.info("Extracted content saved: attempt_id=%s source=%s", attempt_id, source)


# ── Concept analysis ──────────────────────────────────────────

def save_concept_analysis(attempt_id: int, concepts: List[Dict]) -> None:
    conn = get_connection()
    for c in concepts:
        conn.execute(
            """INSERT INTO concept_analysis
               (attempt_id, concept, score, mastery_level, feedback, is_recoverable, recovery_reason)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                attempt_id,
                c.get("concept", ""),
                c.get("score", 0),
                c.get("mastery_level", "weak"),
                c.get("feedback", ""),
                1 if c.get("is_recoverable") else 0,
                c.get("recovery_reason", ""),
            ),
        )
    conn.commit()
    conn.close()
    logger.info("Concept analysis saved: attempt_id=%s concepts=%d", attempt_id, len(concepts))


def get_concept_analysis(attempt_id: int) -> List[Dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM concept_analysis WHERE attempt_id = ?", (attempt_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Study plan ────────────────────────────────────────────────

def save_study_plan(attempt_id: int, plan: Dict, duration_days: int) -> None:
    conn = get_connection()
    conn.execute(
        "INSERT INTO study_plans (attempt_id, plan_json, duration_days) VALUES (?, ?, ?)",
        (attempt_id, json.dumps(plan), duration_days),
    )
    conn.commit()
    conn.close()
    logger.info("Study plan saved: attempt_id=%s days=%d", attempt_id, duration_days)


def get_study_plan(attempt_id: int) -> Optional[Dict]:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM study_plans WHERE attempt_id = ? ORDER BY created_at DESC LIMIT 1",
        (attempt_id,),
    ).fetchone()
    conn.close()
    if row:
        d = dict(row)
        d["plan_json"] = json.loads(d["plan_json"])
        return d
    return None


# ── Progress snapshots ────────────────────────────────────────

def save_progress_snapshot(student_id: int, subject: str, snapshot: Dict) -> None:
    conn = get_connection()
    conn.execute(
        "INSERT INTO progress_snapshots (student_id, subject, snapshot_json) VALUES (?, ?, ?)",
        (student_id, subject, json.dumps(snapshot)),
    )
    conn.commit()
    conn.close()


def get_progress_snapshots(student_id: int) -> List[Dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM progress_snapshots WHERE student_id = ? ORDER BY snapped_at ASC",
        (student_id,),
    ).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        d["snapshot_json"] = json.loads(d["snapshot_json"])
        result.append(d)
    return result
