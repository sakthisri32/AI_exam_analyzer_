"""
utils/planner.py
----------------
Generate or refine personalized revision plans.
Used when AI-generated plan needs local enrichment or as standalone fallback.
"""

from typing import Dict, List

from utils.logger import get_logger

logger = get_logger(__name__)


def build_fallback_plan(concepts: List[Dict], duration_days: int = 7) -> Dict:
    """
    Build a simple revision plan from concept list when AI plan is unavailable.
    Prioritizes weak concepts first, then moderate.
    """
    weak = [c for c in concepts if c.get("mastery_level") == "weak"]
    moderate = [c for c in concepts if c.get("mastery_level") == "moderate"]
    strong = [c for c in concepts if c.get("mastery_level") == "strong"]

    priority_concepts = weak + moderate + strong

    days = []
    for day_num in range(1, duration_days + 1):
        if priority_concepts:
            idx = (day_num - 1) % len(priority_concepts)
            concept = priority_concepts[idx]
            tasks = _generate_tasks(concept)
        else:
            concept = {"concept": "General Revision"}
            tasks = ["Review all topics", "Attempt practice questions", "Summarize key formulas"]

        days.append({
            "day": day_num,
            "focus": concept.get("concept", "General Revision"),
            "tasks": tasks,
            "duration_hours": 2 if concept.get("mastery_level") == "weak" else 1,
        })

    logger.info("Fallback study plan built: %d days, %d priority concepts", duration_days, len(priority_concepts))
    return {"duration_days": duration_days, "days": days}


def _generate_tasks(concept: Dict) -> List[str]:
    """Return task list for a concept based on mastery level."""
    name = concept.get("concept", "topic")
    level = concept.get("mastery_level", "moderate")

    if level == "weak":
        return [
            f"Read foundational notes on {name}",
            f"Watch a beginner tutorial video on {name}",
            f"Solve 5 basic practice problems",
            f"Write a summary in your own words",
        ]
    elif level == "moderate":
        return [
            f"Review key formulas and concepts in {name}",
            f"Attempt 5 medium-difficulty problems",
            f"Identify and correct previous mistakes",
        ]
    else:
        return [
            f"Attempt 3 advanced problems on {name}",
            f"Time yourself and check accuracy",
        ]


def enrich_plan_with_resources(plan: Dict, recommendations: Dict[str, List]) -> Dict:
    """Attach matching resources to each day in the study plan."""
    days = plan.get("days", [])
    for day in days:
        focus = day.get("focus", "")
        # Find best matching resource key
        resources = recommendations.get(focus, [])
        if not resources:
            # Try partial match
            for key in recommendations:
                if focus.lower() in key.lower() or key.lower() in focus.lower():
                    resources = recommendations[key]
                    break
        day["resources"] = resources[:2]  # Attach top 2 resources per day
    plan["days"] = days
    return plan
