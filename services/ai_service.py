"""
services/ai_service.py
----------------------
Central AI service manager for ExamGap AI.

Priority:
  1. Gemini API
  2. Ollama (local)
  3. Structured safe fallback response (score-based, always works)
"""

import json
import re
from typing import Any, Dict, List, Optional

from services.gemini_service import call_gemini
from services.ollama_service import call_ollama
from utils.logger import get_logger

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are ExamGap AI, an expert educational analyst.
You analyze student exam performance, identify concept-level weaknesses,
and provide structured, actionable feedback in valid JSON format.
Always respond with ONLY valid JSON — no markdown fences, no preamble."""


def ask_ai(prompt: str) -> str:
    result = call_gemini(prompt, SYSTEM_PROMPT)
    if result:
        logger.info("AI provider used: Gemini")
        return result

    logger.warning("Gemini failed – falling back to Ollama")
    result = call_ollama(prompt, SYSTEM_PROMPT)
    if result:
        logger.info("AI provider used: Ollama (fallback)")
        return result

    logger.error("Both Gemini and Ollama failed – using safe fallback response")
    return json.dumps({"error": "AI unavailable", "concepts": [], "study_plan": {"days": []}, "summary": ""})


def _extract_json(text: str) -> Any:
    clean = re.sub(r"```(?:json)?", "", text).strip().strip("`").strip()
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", clean, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise


def analyze_exam(
    student_name: str,
    subject: str,
    exam_name: str,
    learning_goal: str,
    csv_data: List[Dict],
    ocr_text: str,
    plan_days: int = 7,
) -> Dict:
    prompt = _build_analysis_prompt(
        student_name, subject, exam_name, learning_goal, csv_data, ocr_text, plan_days
    )
    raw = ask_ai(prompt)

    try:
        result = _extract_json(raw)

        if not result.get("concepts"):
            logger.warning("AI returned empty concepts – using score-based fallback")
            result["concepts"] = _fallback_concepts(csv_data)

        if not result.get("summary"):
            result["summary"] = _build_summary(student_name, exam_name, result["concepts"])

        if not result.get("overall_score_percent"):
            result["overall_score_percent"] = _compute_avg(csv_data)

        if not result.get("study_plan") or not result["study_plan"].get("days"):
            logger.warning("AI returned empty study plan – using fallback plan")
            result["study_plan"] = _fallback_plan(result["concepts"], plan_days)

        if not result.get("strengths"):
            result["strengths"] = [
                c["concept"] for c in result["concepts"]
                if c.get("mastery_level") == "strong"
            ]

        logger.info(
            "Analysis complete: student=%s concepts=%d score=%.1f%%",
            student_name,
            len(result["concepts"]),
            result["overall_score_percent"],
        )
        return result

    except Exception as exc:
        logger.error("JSON parse failed: %s | raw=%s", exc, raw[:300])
        concepts = _fallback_concepts(csv_data)
        return {
            "summary": _build_summary(student_name, exam_name, concepts),
            "overall_score_percent": _compute_avg(csv_data),
            "concepts": concepts,
            "strengths": [c["concept"] for c in concepts if c["mastery_level"] == "strong"],
            "recurring_mistakes": _detect_mistakes(concepts),
            "study_plan": _fallback_plan(concepts, plan_days),
        }


def _build_analysis_prompt(
    student_name, subject, exam_name, learning_goal, csv_data, ocr_text, plan_days
) -> str:
    csv_summary = json.dumps(csv_data[:20], indent=2)
    ocr_excerpt = ocr_text[:1500] if ocr_text else "Not provided"

    return f"""
Analyze this student's exam performance and return a JSON object.

STUDENT: {student_name}
SUBJECT: {subject}
EXAM: {exam_name}
LEARNING GOAL: {learning_goal or "General improvement"}
PLAN DURATION: {plan_days} days

CSV EXAM DATA (topics, marks, max_marks):
{csv_summary}

ANSWER SHEET TEXT (OCR/PDF):
{ocr_excerpt}

Return a JSON object with EXACTLY this structure:
{{
  "summary": "2-3 sentence overall performance summary",
  "overall_score_percent": 72.5,
  "concepts": [
    {{
      "concept": "Concept name",
      "score": 45.0,
      "max_score": 100.0,
      "mastery_level": "weak",
      "feedback": "Why the student is weak here and what to do",
      "is_recoverable": true,
      "recovery_reason": "Why this can be improved quickly with focused study"
    }}
  ],
  "recurring_mistakes": ["mistake 1", "mistake 2"],
  "strengths": ["Concept that scored well"],
  "study_plan": {{
    "duration_days": {plan_days},
    "days": [
      {{
        "day": 1,
        "focus": "Concept Name",
        "tasks": ["task 1", "task 2", "task 3"],
        "duration_hours": 2
      }}
    ]
  }}
}}

STRICT RULES:
- mastery_level must be exactly one of: "strong", "moderate", "weak"
- strong  = score >= 70 percent of max_marks
- moderate = score 40-69 percent of max_marks
- weak = score below 40 percent of max_marks
- is_recoverable = true if concept can be mastered within 2 weeks
- Include EVERY concept from the CSV data
- overall_score_percent = total marks divided by total max_marks times 100
- Return ONLY the JSON object, no extra text, no markdown
"""


def _fallback_concepts(csv_data: List[Dict]) -> List[Dict]:
    concepts = []
    for row in csv_data:
        topic = (
            row.get("topic")
            or row.get("concept")
            or row.get("subject")
            or row.get("name")
            or "Unknown"
        )
        score = _safe_float(row.get("marks") or row.get("score") or 0)
        max_s = _safe_float(row.get("max_marks") or row.get("max_score") or row.get("total") or 100)
        if max_s == 0:
            max_s = 100

        pct = (score / max_s) * 100

        if pct >= 70:
            level = "strong"
            feedback = f"Good understanding of {topic}. Keep practising to maintain this level."
            recoverable = False
            reason = "Already at a strong level — maintain with periodic revision."
        elif pct >= 40:
            level = "moderate"
            feedback = f"Partial understanding of {topic}. Focus on filling gaps in core concepts."
            recoverable = True
            reason = "Close to strong level — targeted practice can close the gap quickly."
        else:
            level = "weak"
            feedback = f"Significant gaps in {topic}. Start from fundamentals and build up."
            recoverable = pct >= 20
            reason = (
                "Some foundation exists — consistent study can recover this."
                if pct >= 20
                else "Fundamental gaps — needs dedicated study from basics."
            )

        concepts.append({
            "concept": str(topic).strip(),
            "score": score,
            "max_score": max_s,
            "mastery_level": level,
            "feedback": feedback,
            "is_recoverable": recoverable,
            "recovery_reason": reason,
        })

    return concepts


def _compute_avg(csv_data: List[Dict]) -> float:
    if not csv_data:
        return 0.0
    total = sum(_safe_float(r.get("marks") or r.get("score") or 0) for r in csv_data)
    max_t = sum(_safe_float(r.get("max_marks") or r.get("max_score") or r.get("total") or 100) for r in csv_data)
    return round((total / max_t) * 100, 1) if max_t > 0 else 0.0


def _build_summary(student_name: str, exam_name: str, concepts: List[Dict]) -> str:
    if not concepts:
        return f"{student_name} completed {exam_name}. Upload CSV data for detailed analysis."

    weak = [c["concept"] for c in concepts if c["mastery_level"] == "weak"]
    strong = [c["concept"] for c in concepts if c["mastery_level"] == "strong"]
    total = len(concepts)

    summary = f"{student_name} attempted {exam_name} covering {total} concept(s). "
    if strong:
        summary += f"Strong in: {', '.join(strong[:3])}. "
    if weak:
        summary += f"Needs improvement in: {', '.join(weak[:3])}. "
        summary += "Follow the personalized revision plan to close these gaps."
    else:
        summary += "Overall performance is good. Keep up the consistent effort!"

    return summary


def _detect_mistakes(concepts: List[Dict]) -> List[str]:
    return [
        f"Incomplete understanding of {c['concept']} fundamentals"
        for c in concepts if c["mastery_level"] == "weak"
    ][:3]


def _fallback_plan(concepts: List[Dict], plan_days: int) -> Dict:
    weak = [c for c in concepts if c["mastery_level"] == "weak"]
    moderate = [c for c in concepts if c["mastery_level"] == "moderate"]
    priority = weak + moderate or concepts

    days = []
    for i in range(1, plan_days + 1):
        concept = priority[(i - 1) % len(priority)]
        focus = concept.get("concept", "General Revision")
        level = concept.get("mastery_level", "moderate")

        if level == "weak":
            tasks = [
                f"Read foundational notes on {focus}",
                f"Watch a beginner tutorial on {focus}",
                "Solve 5 basic practice problems",
                "Write a one-page summary in your own words",
            ]
            hours = 2
        elif level == "moderate":
            tasks = [
                f"Review key formulas and concepts in {focus}",
                "Attempt 5 medium-difficulty problems",
                "Identify and correct previous mistakes",
            ]
            hours = 1
        else:
            tasks = [
                f"Attempt 3 advanced problems on {focus}",
                "Time yourself and check accuracy",
            ]
            hours = 1

        days.append({"day": i, "focus": focus, "tasks": tasks, "duration_hours": hours})

    return {"duration_days": plan_days, "days": days}


def _safe_float(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0