"""
tests/test_api.py
-----------------
Sanity tests for FastAPI endpoints using TestClient.
"""

import io
import json
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

SAMPLE_CSV = b"topic,marks,max_marks\nAlgebra,18,25\nCalculus,8,25\n"

MOCK_ANALYSIS = {
    "summary": "Test summary",
    "overall_score_percent": 65.0,
    "concepts": [
        {
            "concept": "Algebra",
            "score": 18,
            "max_score": 25,
            "mastery_level": "moderate",
            "feedback": "Practice more",
            "is_recoverable": True,
            "recovery_reason": "Basic concept",
        },
        {
            "concept": "Calculus",
            "score": 8,
            "max_score": 25,
            "mastery_level": "weak",
            "feedback": "Needs work",
            "is_recoverable": True,
            "recovery_reason": "Can improve with focus",
        },
    ],
    "strengths": [],
    "recurring_mistakes": [],
    "study_plan": {
        "duration_days": 7,
        "days": [{"day": 1, "focus": "Calculus", "tasks": ["Read notes"], "duration_hours": 2}],
    },
}


def test_health_check():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_upload_csv_valid():
    resp = client.post(
        "/api/v1/upload/csv",
        files={"file": ("exam.csv", io.BytesIO(SAMPLE_CSV), "text/csv")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 2
    assert data["rows"][0]["topic"] == "Algebra"


def test_upload_csv_wrong_type():
    resp = client.post(
        "/api/v1/upload/csv",
        files={"file": ("exam.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert resp.status_code == 400


def test_analyze_endpoint():
    with patch("api.routes.analyze_exam", return_value=MOCK_ANALYSIS):
        resp = client.post(
            "/api/v1/analyze",
            data={
                "student_name": "TestStudent",
                "subject": "Mathematics",
                "exam_name": "Unit Test 1",
                "learning_goal": "Improve weak areas",
                "plan_days": "7",
            },
            files={"csv_file": ("exam.csv", io.BytesIO(SAMPLE_CSV), "text/csv")},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert "concepts" in data
    assert "heatmap" in data
    assert "study_plan" in data


def test_student_history_not_found():
    resp = client.get("/api/v1/student/NonExistentStudent999/history")
    assert resp.status_code == 404


def test_student_progress_not_found():
    resp = client.get("/api/v1/student/NonExistentStudent999/progress")
    assert resp.status_code == 404
