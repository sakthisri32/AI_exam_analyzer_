"""
api/routes.py
-------------
All FastAPI route definitions for ExamGap AI.
Each route validates input, delegates to service/utility layers, and returns structured JSON.
"""

import os
import uuid
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from config.settings import UPLOAD_FOLDER
from database import db
from services.ai_service import analyze_exam
from utils.analytics import (
    build_heatmap_data,
    compute_progress_trend,
    compute_recovery_priority,
    find_recurring_weak_concepts,
)
from utils.csv_parser import compute_total_score, parse_csv
from utils.logger import get_logger
from utils.ocr_processor import extract_text_from_image
from utils.pdf_extractor import extract_text_from_pdf
from utils.planner import build_fallback_plan, enrich_plan_with_resources
from utils.recommender import get_recommendations
from utils.validators import (
    validate_answer_sheet,
    validate_csv_file,
    validate_file_size,
    validate_student_name,
)

logger = get_logger(__name__)
router = APIRouter()


# ── Health check ──────────────────────────────────────────────

@router.get("/health")
def health_check():
    return {"status": "ok", "service": "ExamGap AI"}


# ── Upload CSV ────────────────────────────────────────────────

@router.post("/upload/csv")
async def upload_csv(file: UploadFile = File(...)):
    """Upload and parse a CSV exam results file."""
    content = await file.read()

    ok, msg = validate_file_size(content, file.filename)
    if not ok:
        raise HTTPException(status_code=413, detail=msg)

    ok, msg = validate_csv_file(file.filename)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    rows, preview = parse_csv(content)
    logger.info("CSV upload: %s → %d rows", file.filename, len(rows))

    return {"rows": rows, "preview": preview, "count": len(rows)}


# ── Upload answer sheet (image / PDF) ─────────────────────────

@router.post("/upload/file")
async def upload_answer_sheet(file: UploadFile = File(...)):
    """Upload an answer sheet image or PDF and extract text."""
    content = await file.read()

    ok, msg = validate_file_size(content, file.filename)
    if not ok:
        raise HTTPException(status_code=413, detail=msg)

    ok, msg = validate_answer_sheet(file.filename)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    ext = os.path.splitext(file.filename)[1].lower()

    # Save file to disk
    saved_name = f"{uuid.uuid4().hex}{ext}"
    saved_path = os.path.join(UPLOAD_FOLDER, saved_name)
    with open(saved_path, "wb") as f:
        f.write(content)
    logger.info("File saved: %s", saved_path)

    # Extract text
    if ext == ".pdf":
        extracted_text = extract_text_from_pdf(content)
        source = "pdf"
    else:
        extracted_text = extract_text_from_image(content)
        source = "ocr"

    logger.info("Text extracted via %s: %d chars", source, len(extracted_text))

    return {
        "extracted_text": extracted_text,
        "source": source,
        "saved_path": saved_path,
        "char_count": len(extracted_text),
    }


# ── Main analysis endpoint ────────────────────────────────────

@router.post("/analyze")
async def analyze(
    student_name: str = Form(...),
    subject: str = Form(...),
    exam_name: str = Form(...),
    learning_goal: str = Form(""),
    plan_days: int = Form(7),
    csv_file: Optional[UploadFile] = File(None),
    answer_file: Optional[UploadFile] = File(None),
):
    """
    Full analysis pipeline:
    1. Validate inputs
    2. Parse CSV + extract text
    3. Run AI analysis
    4. Store in DB
    5. Generate recommendations + study plan
    6. Return full result
    """
    # Validate
    ok, msg = validate_student_name(student_name)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    csv_rows = []
    ocr_text = ""

    # Parse CSV
    if csv_file:
        csv_content = await csv_file.read()
        csv_rows, _ = parse_csv(csv_content)
        logger.info("CSV parsed: %d rows for student=%s", len(csv_rows), student_name)

    # Extract answer sheet
    if answer_file:
        file_content = await answer_file.read()
        ext = os.path.splitext(answer_file.filename)[1].lower()
        if ext == ".pdf":
            ocr_text = extract_text_from_pdf(file_content)
        else:
            ocr_text = extract_text_from_image(file_content)
        logger.info("Answer sheet extracted: %d chars", len(ocr_text))

    # Compute scores
    total_score, max_score = compute_total_score(csv_rows)

    # DB: upsert student + create attempt
    student_id = db.upsert_student(student_name)
    attempt_id = db.create_test_attempt(
        student_id=student_id,
        subject=subject,
        exam_name=exam_name,
        learning_goal=learning_goal,
        total_score=total_score,
        max_score=max_score,
    )

    # Save extracted content
    if csv_rows:
        db.save_extracted_content(attempt_id, "csv", "", {"rows": csv_rows})
    if ocr_text:
        db.save_extracted_content(attempt_id, "ocr" if not (answer_file and answer_file.filename.endswith(".pdf")) else "pdf", ocr_text, {})

    # AI analysis
    logger.info("Starting AI analysis for attempt_id=%d", attempt_id)
    analysis = analyze_exam(
        student_name=student_name,
        subject=subject,
        exam_name=exam_name,
        learning_goal=learning_goal,
        csv_data=csv_rows,
        ocr_text=ocr_text,
        plan_days=plan_days,
    )

    concepts = analysis.get("concepts", [])

    # Save concept analysis to DB
    if concepts:
        db.save_concept_analysis(attempt_id, concepts)

    # Generate recommendations
    recommendations = get_recommendations(concepts, subject=subject)

    # Study plan: use AI plan or build fallback
    study_plan = analysis.get("study_plan", {})
    if not study_plan.get("days"):
        study_plan = build_fallback_plan(concepts, plan_days)
    study_plan = enrich_plan_with_resources(study_plan, recommendations)

    # Save study plan
    db.save_study_plan(attempt_id, study_plan, plan_days)

    # Save progress snapshot
    db.save_progress_snapshot(student_id, subject, {
        "overall_score_percent": analysis.get("overall_score_percent", 0),
        "concepts": concepts,
        "exam_name": exam_name,
    })

    # Build heatmap
    heatmap = build_heatmap_data(concepts)
    recovery_priority = compute_recovery_priority(heatmap)

    logger.info("Analysis complete: attempt_id=%d concepts=%d", attempt_id, len(concepts))

    return {
        "attempt_id": attempt_id,
        "student_id": student_id,
        "summary": analysis.get("summary", ""),
        "overall_score_percent": analysis.get("overall_score_percent", 0),
        "total_score": total_score,
        "max_score": max_score,
        "concepts": concepts,
        "strengths": analysis.get("strengths", []),
        "recurring_mistakes": analysis.get("recurring_mistakes", []),
        "study_plan": study_plan,
        "recommendations": recommendations,
        "heatmap": heatmap,
        "recovery_priority": recovery_priority,
    }


# ── Student history ───────────────────────────────────────────

@router.get("/student/{student_name}/history")
def get_student_history(student_name: str):
    student = db.get_student_by_name(student_name)
    if not student:
        raise HTTPException(status_code=404, detail=f"Student '{student_name}' not found")
    attempts = db.get_student_attempts(student["id"])
    return {"student": student, "attempts": attempts}


@router.get("/student/{student_name}/progress")
def get_student_progress(student_name: str):
    student = db.get_student_by_name(student_name)
    if not student:
        raise HTTPException(status_code=404, detail=f"Student '{student_name}' not found")
    snapshots = db.get_progress_snapshots(student["id"])
    trend = compute_progress_trend(snapshots)
    recurring = find_recurring_weak_concepts(snapshots)
    return {"trend": trend, "recurring_weak_concepts": recurring}


@router.get("/student/{student_name}/heatmap")
def get_student_heatmap(student_name: str):
    student = db.get_student_by_name(student_name)
    if not student:
        raise HTTPException(status_code=404, detail=f"Student '{student_name}' not found")
    attempts = db.get_student_attempts(student["id"])
    if not attempts:
        return {"heatmap": [], "recovery_priority": []}
    latest = attempts[0]
    concepts = db.get_concept_analysis(latest["id"])
    heatmap = build_heatmap_data(concepts)
    recovery = compute_recovery_priority(heatmap)
    return {"heatmap": heatmap, "recovery_priority": recovery}
