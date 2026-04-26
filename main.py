"""
main.py
-------
FastAPI backend entry point for ExamGap AI.
Run with: uvicorn main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router
from database.db import init_db
from utils.logger import get_logger

logger = get_logger("main")

# ── Initialise DB on startup ──────────────────────────────────
init_db()

# ── App instance ──────────────────────────────────────────────
app = FastAPI(
    title="ExamGap AI",
    description="AI-Powered Exam Performance Analyzer & Gap Finder",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS (allow Streamlit frontend) ───────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register routes ───────────────────────────────────────────
app.include_router(router, prefix="/api/v1")

logger.info("ExamGap AI backend started on port 8000")
