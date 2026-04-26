"""
config/settings.py
------------------
Central configuration for ExamGap AI.
All settings read from environment variables with sensible defaults.
"""

import os
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()


# ── AI Provider ──────────────────────────────────────────────
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")

# ── FastAPI Backend ───────────────────────────────────────────
BACKEND_HOST: str = os.getenv("BACKEND_HOST", "localhost")
BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "8000"))
BACKEND_BASE_URL: str = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")

# ── Database ──────────────────────────────────────────────────
DATABASE_PATH: str = os.getenv("DATABASE_PATH", "database/examgap.db")

# ── File Uploads ──────────────────────────────────────────────
UPLOAD_FOLDER: str = os.getenv("UPLOAD_FOLDER", "uploads")
MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
MAX_UPLOAD_SIZE_BYTES: int = MAX_UPLOAD_SIZE_MB * 1024 * 1024

# ── OCR ───────────────────────────────────────────────────────
TESSERACT_CMD: str = os.getenv("TESSERACT_CMD", "")  # empty = auto-detect

# ── Logging ───────────────────────────────────────────────────
LOG_FOLDER: str = os.getenv("LOG_FOLDER", "logs")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE: str = os.path.join(LOG_FOLDER, "app.log")

# ── AI Retry ──────────────────────────────────────────────────
AI_RETRY_COUNT: int = int(os.getenv("AI_RETRY_COUNT", "2"))
AI_TIMEOUT_SECONDS: int = int(os.getenv("AI_TIMEOUT_SECONDS", "30"))

# ── Resource Dataset ──────────────────────────────────────────
RESOURCES_CSV_PATH: str = os.path.join("data", "resources.csv")

# ── Ensure folders exist ──────────────────────────────────────
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(LOG_FOLDER, exist_ok=True)
os.makedirs("database", exist_ok=True)
