"""
utils/analytics.py
------------------
Analytics and progress computation for ExamGap AI.
Builds heatmap data, recovery predictions, and trend analysis.
"""

from typing import Dict, List, Tuple

from utils.logger import get_logger

logger = get_logger(__name__)


def build_heatmap_data(concepts: List[Dict]) -> List[Dict]:
    """
    Convert concept analysis list into heatmap-ready data.

    Returns list of:
      { concept, score_pct, mastery_level, color, is_recoverable, recovery_reason }
    """
    heatmap = []
    for c in concepts:
        score = c.get("score", 0)
        max_s = c.get("max_score", 100) or 100
        pct = round((score / max_s) * 100, 1) if max_s > 0 else 0

        level = c.get("mastery_level", "weak")
        color = {"strong": "#22c55e", "moderate": "#eab308", "weak": "#ef4444"}.get(level, "#ef4444")

        heatmap.append({
            "concept": c.get("concept", "Unknown"),
            "score_pct": pct,
            "mastery_level": level,
            "color": color,
            "is_recoverable": c.get("is_recoverable", False),
            "recovery_reason": c.get("recovery_reason", ""),
            "feedback": c.get("feedback", ""),
        })

    # Sort: weak first, then moderate, then strong
    order = {"weak": 0, "moderate": 1, "strong": 2}
    heatmap.sort(key=lambda x: order.get(x["mastery_level"], 3))
    return heatmap


def compute_recovery_priority(heatmap: List[Dict]) -> List[Dict]:
    """
    Among weak/moderate concepts, rank by recovery ease.
    Recoverable concepts get higher priority.
    """
    weak_moderate = [h for h in heatmap if h["mastery_level"] in ("weak", "moderate")]
    recoverable = [h for h in weak_moderate if h["is_recoverable"]]
    non_recoverable = [h for h in weak_moderate if not h["is_recoverable"]]

    # Sort recoverable by score (higher score = closer to threshold = easier to fix)
    recoverable.sort(key=lambda x: x["score_pct"], reverse=True)

    result = []
    for i, item in enumerate(recoverable):
        result.append({**item, "priority": i + 1, "effort": "Low → High"})
    for i, item in enumerate(non_recoverable):
        result.append({**item, "priority": len(recoverable) + i + 1, "effort": "High"})

    return result


def compute_progress_trend(snapshots: List[Dict]) -> Dict:
    """
    Compute score and concept trend across multiple test attempts.

    Args:
        snapshots: list of progress_snapshot dicts from DB

    Returns:
        { dates, scores, weak_counts, moderate_counts, strong_counts }
    """
    dates, scores = [], []
    weak_counts, moderate_counts, strong_counts = [], [], []

    for snap in snapshots:
        data = snap.get("snapshot_json", {})
        dates.append(snap.get("snapped_at", "")[:10])
        scores.append(data.get("overall_score_percent", 0))

        concepts = data.get("concepts", [])
        weak_counts.append(sum(1 for c in concepts if c.get("mastery_level") == "weak"))
        moderate_counts.append(sum(1 for c in concepts if c.get("mastery_level") == "moderate"))
        strong_counts.append(sum(1 for c in concepts if c.get("mastery_level") == "strong"))

    return {
        "dates": dates,
        "scores": scores,
        "weak_counts": weak_counts,
        "moderate_counts": moderate_counts,
        "strong_counts": strong_counts,
    }


def find_recurring_weak_concepts(snapshots: List[Dict]) -> List[Tuple[str, int]]:
    """
    Find concepts that appear as weak across multiple test attempts.
    Returns list of (concept_name, frequency) sorted by frequency descending.
    """
    frequency: Dict[str, int] = {}

    for snap in snapshots:
        data = snap.get("snapshot_json", {})
        for c in data.get("concepts", []):
            if c.get("mastery_level") == "weak":
                name = c.get("concept", "")
                if name:
                    frequency[name] = frequency.get(name, 0) + 1

    sorted_concepts = sorted(frequency.items(), key=lambda x: x[1], reverse=True)
    return sorted_concepts
