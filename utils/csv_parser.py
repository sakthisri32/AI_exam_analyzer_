"""
utils/csv_parser.py
-------------------
Parse exam result CSV files uploaded by students.

Expected CSV columns (flexible):
  topic / concept / subject  – concept name
  marks / score              – marks obtained
  max_marks / max_score / total – maximum marks
  percentage                 – optional, computed if missing
"""

import io
from typing import Dict, List, Tuple

import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)

# Aliases: normalized name → possible CSV column names
_COLUMN_ALIASES: Dict[str, List[str]] = {
    "topic": ["topic", "concept", "subject", "unit", "chapter", "module", "name"],
    "marks": ["marks", "score", "obtained", "marks_obtained", "scored"],
    "max_marks": ["max_marks", "max_score", "total", "total_marks", "out_of", "maximum"],
    "percentage": ["percentage", "percent", "pct", "%"],
}


def _resolve_column(df: pd.DataFrame, field: str) -> str:
    """Return the actual column name in df that matches the field alias list."""
    aliases = _COLUMN_ALIASES.get(field, [field])
    df_cols_lower = {c.lower().strip(): c for c in df.columns}
    for alias in aliases:
        if alias.lower() in df_cols_lower:
            return df_cols_lower[alias.lower()]
    return ""


def parse_csv(file_bytes: bytes) -> Tuple[List[Dict], str]:
    """
    Parse CSV bytes into a list of dicts and a raw text preview.

    Returns:
        (rows, preview_text)  where rows is a list of normalized dicts
    """
    try:
        df = pd.read_csv(io.BytesIO(file_bytes))
        df.columns = [str(c).strip() for c in df.columns]
        logger.info("CSV loaded: %d rows, %d columns: %s", len(df), len(df.columns), list(df.columns))

        topic_col = _resolve_column(df, "topic")
        marks_col = _resolve_column(df, "marks")
        max_col = _resolve_column(df, "max_marks")
        pct_col = _resolve_column(df, "percentage")

        if not topic_col:
            logger.warning("No topic/concept column found in CSV – using first column")
            topic_col = df.columns[0]

        rows = []
        for _, row in df.iterrows():
            topic = str(row.get(topic_col, "Unknown")).strip()

            marks = 0.0
            if marks_col:
                try:
                    marks = float(row[marks_col])
                except (ValueError, TypeError):
                    marks = 0.0

            max_marks = 100.0
            if max_col:
                try:
                    max_marks = float(row[max_col])
                except (ValueError, TypeError):
                    max_marks = 100.0

            if pct_col:
                try:
                    pct = float(row[pct_col])
                except (ValueError, TypeError):
                    pct = (marks / max_marks * 100) if max_marks > 0 else 0.0
            else:
                pct = (marks / max_marks * 100) if max_marks > 0 else 0.0

            rows.append({
                "topic": topic,
                "marks": marks,
                "max_marks": max_marks,
                "percentage": round(pct, 2),
            })

        preview = df.to_string(index=False)
        logger.info("CSV parsed successfully: %d concepts extracted", len(rows))
        return rows, preview

    except Exception as exc:
        logger.error("CSV parse error: %s", exc)
        return [], f"Error parsing CSV: {exc}"


def compute_total_score(rows: List[Dict]) -> Tuple[float, float]:
    """Return (total_marks_obtained, total_max_marks)."""
    total = sum(r.get("marks", 0) for r in rows)
    max_t = sum(r.get("max_marks", 0) for r in rows)
    return total, max_t
