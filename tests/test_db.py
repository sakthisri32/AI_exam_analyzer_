"""
tests/test_db.py
----------------
Unit tests for database operations.
Uses a temporary in-memory DB to avoid polluting the real database.
"""

import os
import tempfile
import pytest

# Patch DATABASE_PATH before importing db
os.environ["DATABASE_PATH"] = ":memory:"

from database.db import (
    init_db,
    upsert_student,
    create_test_attempt,
    save_extracted_content,
    save_concept_analysis,
    get_concept_analysis,
    get_student_attempts,
    save_study_plan,
    get_study_plan,
    save_progress_snapshot,
    get_progress_snapshots,
)


@pytest.fixture(autouse=True)
def fresh_db(monkeypatch):
    """Use in-memory SQLite for each test."""
    import database.db as db_module
    import sqlite3

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(db_module.CREATE_TABLES_SQL)
    conn.commit()

    monkeypatch.setattr(db_module, "get_connection", lambda: conn)
    yield
    conn.close()


def test_upsert_student_creates_new():
    sid = upsert_student("Alice")
    assert sid is not None
    assert isinstance(sid, int)


def test_upsert_student_returns_existing():
    sid1 = upsert_student("Bob")
    sid2 = upsert_student("Bob")
    assert sid1 == sid2


def test_create_test_attempt():
    sid = upsert_student("Charlie")
    aid = create_test_attempt(sid, "Math", "Midterm", "Pass with distinction", 75, 100)
    assert aid is not None
    attempts = get_student_attempts(sid)
    assert len(attempts) == 1
    assert attempts[0]["exam_name"] == "Midterm"


def test_save_and_get_concept_analysis():
    sid = upsert_student("Diana")
    aid = create_test_attempt(sid, "Physics", "Unit Test", "", 60, 100)
    concepts = [
        {"concept": "Mechanics", "score": 30, "mastery_level": "weak",
         "feedback": "Needs work", "is_recoverable": True, "recovery_reason": "Basic topic"},
        {"concept": "Optics", "score": 80, "mastery_level": "strong",
         "feedback": "Great!", "is_recoverable": False, "recovery_reason": ""},
    ]
    save_concept_analysis(aid, concepts)
    saved = get_concept_analysis(aid)
    assert len(saved) == 2
    names = [c["concept"] for c in saved]
    assert "Mechanics" in names
    assert "Optics" in names


def test_save_and_get_study_plan():
    sid = upsert_student("Eve")
    aid = create_test_attempt(sid, "Chemistry", "Final", "", 50, 100)
    plan = {"duration_days": 7, "days": [{"day": 1, "focus": "Organic", "tasks": ["Read notes"]}]}
    save_study_plan(aid, plan, 7)
    retrieved = get_study_plan(aid)
    assert retrieved is not None
    assert retrieved["duration_days"] == 7


def test_progress_snapshots():
    sid = upsert_student("Frank")
    save_progress_snapshot(sid, "Math", {"overall_score_percent": 60, "concepts": []})
    save_progress_snapshot(sid, "Math", {"overall_score_percent": 72, "concepts": []})
    snaps = get_progress_snapshots(sid)
    assert len(snaps) == 2
    assert snaps[0]["snapshot_json"]["overall_score_percent"] == 60
