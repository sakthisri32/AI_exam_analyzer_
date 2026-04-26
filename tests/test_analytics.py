"""
tests/test_analytics.py
------------------------
Tests for analytics utility functions.
"""

import pytest
from utils.analytics import (
    build_heatmap_data,
    compute_recovery_priority,
    compute_progress_trend,
    find_recurring_weak_concepts,
)

SAMPLE_CONCEPTS = [
    {"concept": "Algebra", "score": 18, "max_score": 25, "mastery_level": "moderate",
     "is_recoverable": True, "recovery_reason": "Close to threshold", "feedback": ""},
    {"concept": "Calculus", "score": 8, "max_score": 25, "mastery_level": "weak",
     "is_recoverable": True, "recovery_reason": "Can improve fast", "feedback": ""},
    {"concept": "Trigonometry", "score": 22, "max_score": 25, "mastery_level": "strong",
     "is_recoverable": False, "recovery_reason": "", "feedback": ""},
]


def test_heatmap_data_length():
    heatmap = build_heatmap_data(SAMPLE_CONCEPTS)
    assert len(heatmap) == 3


def test_heatmap_colors():
    heatmap = build_heatmap_data(SAMPLE_CONCEPTS)
    color_map = {h["concept"]: h["color"] for h in heatmap}
    assert color_map["Trigonometry"] == "#22c55e"  # green
    assert color_map["Algebra"] == "#eab308"        # yellow
    assert color_map["Calculus"] == "#ef4444"       # red


def test_heatmap_sorted_weak_first():
    heatmap = build_heatmap_data(SAMPLE_CONCEPTS)
    levels = [h["mastery_level"] for h in heatmap]
    assert levels[0] == "weak"


def test_recovery_priority_excludes_strong():
    heatmap = build_heatmap_data(SAMPLE_CONCEPTS)
    priority = compute_recovery_priority(heatmap)
    names = [p["concept"] for p in priority]
    assert "Trigonometry" not in names


def test_recovery_priority_has_priority_field():
    heatmap = build_heatmap_data(SAMPLE_CONCEPTS)
    priority = compute_recovery_priority(heatmap)
    for p in priority:
        assert "priority" in p
        assert "effort" in p


def test_compute_progress_trend_empty():
    trend = compute_progress_trend([])
    assert trend["dates"] == []
    assert trend["scores"] == []


def test_compute_progress_trend():
    snapshots = [
        {"snapped_at": "2024-01-01 10:00:00", "snapshot_json": {
            "overall_score_percent": 55,
            "concepts": [
                {"concept": "A", "mastery_level": "weak"},
                {"concept": "B", "mastery_level": "strong"},
            ]
        }},
        {"snapped_at": "2024-02-01 10:00:00", "snapshot_json": {
            "overall_score_percent": 70,
            "concepts": [
                {"concept": "A", "mastery_level": "moderate"},
                {"concept": "B", "mastery_level": "strong"},
            ]
        }},
    ]
    trend = compute_progress_trend(snapshots)
    assert trend["scores"] == [55, 70]
    assert trend["weak_counts"] == [1, 0]
    assert trend["strong_counts"] == [1, 1]


def test_find_recurring_weak_concepts():
    snapshots = [
        {"snapshot_json": {"concepts": [
            {"concept": "Calculus", "mastery_level": "weak"},
            {"concept": "Algebra", "mastery_level": "strong"},
        ]}},
        {"snapshot_json": {"concepts": [
            {"concept": "Calculus", "mastery_level": "weak"},
            {"concept": "Statistics", "mastery_level": "weak"},
        ]}},
    ]
    recurring = find_recurring_weak_concepts(snapshots)
    assert recurring[0][0] == "Calculus"
    assert recurring[0][1] == 2
