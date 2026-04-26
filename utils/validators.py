"""
utils/validators.py
-------------------
Input validation helpers for ExamGap AI.
"""

import os
from typing import Tuple

from config.settings import MAX_UPLOAD_SIZE_BYTES
from utils.logger import get_logger

logger = get_logger(__name__)

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}
ALLOWED_PDF_EXTENSIONS = {".pdf"}
ALLOWED_CSV_EXTENSIONS = {".csv"}


def validate_file_size(file_bytes: bytes, filename: str) -> Tuple[bool, str]:
    size = len(file_bytes)
    if size > MAX_UPLOAD_SIZE_BYTES:
        msg = f"File '{filename}' is {size // 1024}KB, max allowed is {MAX_UPLOAD_SIZE_BYTES // 1024 // 1024}MB"
        logger.warning(msg)
        return False, msg
    return True, ""


def validate_csv_file(filename: str) -> Tuple[bool, str]:
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_CSV_EXTENSIONS:
        return False, f"Expected .csv file, got '{ext}'"
    return True, ""


def validate_answer_sheet(filename: str) -> Tuple[bool, str]:
    ext = os.path.splitext(filename)[1].lower()
    if ext in ALLOWED_IMAGE_EXTENSIONS or ext in ALLOWED_PDF_EXTENSIONS:
        return True, ""
    return False, f"Unsupported file type '{ext}'. Use PDF or image (JPG/PNG/etc.)"


def validate_student_name(name: str) -> Tuple[bool, str]:
    if not name or not name.strip():
        return False, "Student name cannot be empty"
    if len(name.strip()) < 2:
        return False, "Student name too short"
    return True, ""
