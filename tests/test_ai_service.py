"""
tests/test_ai_service.py
------------------------
Tests for the AI failover service manager.
Uses mocking to simulate Gemini/Ollama failures.
"""

import json
import pytest
from unittest.mock import patch, MagicMock

from services.ai_service import ask_ai, analyze_exam, _extract_json, _safe_fallback


def test_safe_fallback_is_valid_json():
    result = _safe_fallback()
    data = json.loads(result)
    assert "error" in data
    assert "concepts" in data


def test_extract_json_clean():
    raw = '{"key": "value", "num": 42}'
    result = _extract_json(raw)
    assert result["key"] == "value"
    assert result["num"] == 42


def test_extract_json_with_fences():
    raw = '```json\n{"key": "value"}\n```'
    result = _extract_json(raw)
    assert result["key"] == "value"


def test_extract_json_invalid_raises():
    with pytest.raises(Exception):
        _extract_json("this is not json at all!!")


def test_ask_ai_uses_gemini_first():
    with patch("services.ai_service.call_gemini", return_value='{"ok": true}') as mock_gemini:
        with patch("services.ai_service.call_ollama") as mock_ollama:
            result = ask_ai("test prompt")
            mock_gemini.assert_called_once()
            mock_ollama.assert_not_called()
            assert result == '{"ok": true}'


def test_ask_ai_falls_back_to_ollama():
    with patch("services.ai_service.call_gemini", return_value=None):
        with patch("services.ai_service.call_ollama", return_value='{"ok": true}') as mock_ollama:
            result = ask_ai("test prompt")
            mock_ollama.assert_called_once()
            assert result == '{"ok": true}'


def test_ask_ai_uses_fallback_when_both_fail():
    with patch("services.ai_service.call_gemini", return_value=None):
        with patch("services.ai_service.call_ollama", return_value=None):
            result = ask_ai("test prompt")
            data = json.loads(result)
            assert "error" in data


def test_analyze_exam_returns_dict():
    mock_analysis = json.dumps({
        "summary": "Good effort",
        "overall_score_percent": 65.0,
        "concepts": [
            {
                "concept": "Algebra",
                "score": 18,
                "max_score": 25,
                "mastery_level": "moderate",
                "feedback": "Needs more practice",
                "is_recoverable": True,
                "recovery_reason": "Basic concept",
            }
        ],
        "strengths": ["Geometry"],
        "recurring_mistakes": ["Sign errors"],
        "study_plan": {
            "duration_days": 7,
            "days": [{"day": 1, "focus": "Algebra", "tasks": ["Review notes"], "duration_hours": 2}],
        },
    })

    with patch("services.ai_service.ask_ai", return_value=mock_analysis):
        result = analyze_exam("Alice", "Math", "Midterm", "Pass", [], "", 7)
        assert "concepts" in result
        assert len(result["concepts"]) == 1
        assert result["concepts"][0]["concept"] == "Algebra"
