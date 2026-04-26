"""
utils/recommender.py
--------------------
Concept-to-resource recommendation engine.
Matches weak concepts to resources from the local dataset (data/resources.csv).
"""

import os
from difflib import SequenceMatcher
from typing import Dict, List

import pandas as pd

from config.settings import RESOURCES_CSV_PATH
from utils.logger import get_logger

logger = get_logger(__name__)

# Cache the resource DataFrame in memory
_resource_df: pd.DataFrame = None


def _load_resources() -> pd.DataFrame:
    global _resource_df
    if _resource_df is not None:
        return _resource_df

    if not os.path.exists(RESOURCES_CSV_PATH):
        logger.warning("Resources CSV not found at %s", RESOURCES_CSV_PATH)
        return pd.DataFrame(columns=["subject", "concept", "title", "type", "difficulty", "url_or_reference"])

    try:
        df = pd.read_csv(RESOURCES_CSV_PATH)
        df.columns = [c.lower().strip() for c in df.columns]
        _resource_df = df
        logger.info("Resources loaded: %d entries", len(df))
        return _resource_df
    except Exception as exc:
        logger.error("Failed to load resources: %s", exc)
        return pd.DataFrame()


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def get_recommendations(
    concepts: List[Dict],
    subject: str = "",
    max_per_concept: int = 3,
) -> Dict[str, List[Dict]]:
    """
    For each weak/moderate concept, return up to max_per_concept resources.

    Args:
        concepts: list of concept dicts from AI analysis
        subject: subject name for filtering
        max_per_concept: max resources per concept

    Returns:
        dict: {concept_name: [resource, ...]}
    """
    df = _load_resources()
    results = {}

    weak_concepts = [c for c in concepts if c.get("mastery_level") in ("weak", "moderate")]

    for concept_dict in weak_concepts:
        concept_name = concept_dict.get("concept", "")
        if not concept_name:
            continue

        recommendations = []

        if not df.empty:
            # Filter by subject if possible
            sub_df = df.copy()
            if subject and "subject" in sub_df.columns:
                sub_match = sub_df[sub_df["subject"].str.lower().str.contains(subject.lower(), na=False)]
                if not sub_match.empty:
                    sub_df = sub_match

            # Score each resource by similarity to concept name
            if "concept" in sub_df.columns:
                sub_df = sub_df.copy()
                sub_df["_sim"] = sub_df["concept"].apply(
                    lambda c: _similarity(concept_name, str(c))
                )
                sub_df = sub_df.sort_values("_sim", ascending=False)
                top = sub_df.head(max_per_concept)

                for _, row in top.iterrows():
                    recommendations.append({
                        "title": row.get("title", "Unknown Resource"),
                        "type": row.get("type", "article"),
                        "difficulty": row.get("difficulty", "intermediate"),
                        "url_or_reference": row.get("url_or_reference", ""),
                        "concept": row.get("concept", concept_name),
                    })

        # If no DB matches, add generic fallbacks
        if not recommendations:
            recommendations = _generic_recommendations(concept_name)

        results[concept_name] = recommendations

    logger.info("Recommendations generated for %d concepts", len(results))
    return results


def _generic_recommendations(concept: str) -> List[Dict]:
    """Fallback recommendations when resource DB has no match."""
    return [
        {
            "title": f"Khan Academy – Search: {concept}",
            "type": "video",
            "difficulty": "beginner",
            "url_or_reference": f"https://www.khanacademy.org/search?page_search_query={concept.replace(' ', '+')}",
            "concept": concept,
        },
        {
            "title": f"YouTube – {concept} explained",
            "type": "video",
            "difficulty": "intermediate",
            "url_or_reference": f"https://www.youtube.com/results?search_query={concept.replace(' ', '+')}+explained",
            "concept": concept,
        },
        {
            "title": f"Wikipedia – {concept}",
            "type": "article",
            "difficulty": "intermediate",
            "url_or_reference": f"https://en.wikipedia.org/wiki/{concept.replace(' ', '_')}",
            "concept": concept,
        },
    ]
