"""
tests/test_recommender.py
--------------------------
Unit tests for the recommendation engine.
"""

import pytest
from utils.recommender import get_recommendations, _generic_recommendations


WEAK_CONCEPTS = [
    {"concept": "Calculus", "mastery_level": "weak", "score": 8, "max_score": 25},
    {"concept": "Algebra", "mastery_level": "moderate", "score": 18, "max_score": 25},
    {"concept": "Trigonometry", "mastery_level": "strong", "score": 22, "max_score": 25},
]


def test_recommendations_returned_for_weak():
    recs = get_recommendations(WEAK_CONCEPTS, subject="Mathematics")
    # Should have entries for Calculus and Algebra (weak/moderate), not Trigonometry
    assert "Calculus" in recs
    assert "Algebra" in recs
    assert "Trigonometry" not in recs


def test_recommendations_have_required_keys():
    recs = get_recommendations(WEAK_CONCEPTS, subject="Mathematics")
    for concept_recs in recs.values():
        for r in concept_recs:
            assert "title" in r
            assert "type" in r
            assert "url_or_reference" in r


def test_generic_recommendations_fallback():
    recs = _generic_recommendations("Unknown Concept XYZ")
    assert len(recs) > 0
    for r in recs:
        assert "title" in r
        assert "url_or_reference" in r


def test_empty_concepts_returns_empty():
    recs = get_recommendations([])
    assert recs == {}


def test_strong_concept_excluded():
    strong_only = [{"concept": "Algebra", "mastery_level": "strong", "score": 24, "max_score": 25}]
    recs = get_recommendations(strong_only)
    assert recs == {}
