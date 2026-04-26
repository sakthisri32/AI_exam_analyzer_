"""
tests/test_csv_parser.py
------------------------
Unit tests for the CSV parsing utility.
"""

import pytest
from utils.csv_parser import parse_csv, compute_total_score


SAMPLE_CSV = b"""topic,marks,max_marks
Algebra,18,25
Calculus,8,25
Trigonometry,22,25
Statistics,10,25
"""

ALIAS_CSV = b"""concept,score,total
Newton's Laws,35,50
Thermodynamics,20,50
"""

MINIMAL_CSV = b"""subject
Mathematics
Physics
"""


def test_parse_standard_csv():
    rows, preview = parse_csv(SAMPLE_CSV)
    assert len(rows) == 4
    assert rows[0]["topic"] == "Algebra"
    assert rows[0]["marks"] == 18.0
    assert rows[0]["max_marks"] == 25.0
    assert rows[0]["percentage"] == pytest.approx(72.0)


def test_parse_alias_columns():
    rows, preview = parse_csv(ALIAS_CSV)
    assert len(rows) == 2
    assert rows[0]["marks"] == 35.0
    assert rows[0]["max_marks"] == 50.0


def test_parse_minimal_csv():
    """Should not crash even with minimal CSV."""
    rows, preview = parse_csv(MINIMAL_CSV)
    assert isinstance(rows, list)


def test_compute_total_score():
    rows, _ = parse_csv(SAMPLE_CSV)
    total, max_t = compute_total_score(rows)
    assert total == pytest.approx(58.0)
    assert max_t == pytest.approx(100.0)


def test_parse_invalid_bytes():
    rows, preview = parse_csv(b"this is not csv data!!!")
    # Should return something, not crash
    assert isinstance(rows, list)


def test_percentage_computed():
    rows, _ = parse_csv(SAMPLE_CSV)
    for row in rows:
        assert "percentage" in row
        assert 0 <= row["percentage"] <= 100
