"""
utils/ocr_processor.py
-----------------------
Image OCR pipeline using pytesseract + OpenCV.

Pipeline:
  1. Load image
  2. Grayscale conversion
  3. Denoising
  4. Thresholding (adaptive)
  5. Dilation to connect text
  6. Sharpening
  7. pytesseract extraction
  8. Text cleanup
"""

import os
from typing import Optional

import cv2
import numpy as np
import pytesseract
from PIL import Image

from config.settings import TESSERACT_CMD
from utils.logger import get_logger

logger = get_logger(__name__)

# Set tesseract path if configured
if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
    logger.info("Tesseract path set: %s", TESSERACT_CMD)


def _preprocess_image(img_array: np.ndarray) -> np.ndarray:
    """Apply full preprocessing pipeline for best OCR accuracy."""

    # 1. Convert to grayscale
    if len(img_array.shape) == 3:
        gray = cv2.cvtColor(img_array, cv2.COLOR_BGR2GRAY)
    else:
        gray = img_array.copy()

    # 2. Resize for better OCR (upscale if small)
    h, w = gray.shape
    if w < 800:
        scale = 800 / w
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        logger.debug("Image upscaled by %.2f", scale)

    # 3. Denoise
    denoised = cv2.fastNlMeansDenoising(gray, h=10, templateWindowSize=7, searchWindowSize=21)

    # 4. Adaptive thresholding (handles uneven lighting)
    thresh = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=31,
        C=10,
    )

    # 5. Morphological closing to connect broken characters
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    closed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

    # 6. Sharpen
    sharpen_kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
    sharpened = cv2.filter2D(closed, -1, sharpen_kernel)

    return sharpened


def _clean_text(text: str) -> str:
    """Remove noise characters and normalize whitespace."""
    import re
    # Remove non-printable characters
    text = re.sub(r"[^\x20-\x7E\n]", " ", text)
    # Collapse multiple spaces/newlines
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_image(image_bytes: bytes) -> str:
    """
    Run OCR on image bytes and return cleaned text.
    Tries multiple PSM configs for best result.
    """
    try:
        # Decode to numpy array
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Could not decode image bytes")

        processed = _preprocess_image(img)
        pil_img = Image.fromarray(processed)

        # Try PSM 6 (assume uniform block of text) first
        config_psm6 = "--oem 3 --psm 6"
        text = pytesseract.image_to_string(pil_img, config=config_psm6)

        if len(text.strip()) < 20:
            # Fallback to PSM 11 (sparse text)
            config_psm11 = "--oem 3 --psm 11"
            text = pytesseract.image_to_string(pil_img, config=config_psm11)
            logger.debug("Used PSM 11 fallback for sparse text")

        cleaned = _clean_text(text)
        logger.info("OCR completed: %d characters extracted", len(cleaned))
        return cleaned

    except pytesseract.TesseractNotFoundError:
        logger.error("Tesseract not found. Install it and set TESSERACT_CMD in .env")
        return "[OCR Error: Tesseract not installed]"
    except Exception as exc:
        logger.error("OCR error: %s", exc)
        return f"[OCR Error: {exc}]"


def extract_text_from_image_path(path: str) -> str:
    """Convenience wrapper for file path."""
    with open(path, "rb") as f:
        return extract_text_from_image(f.read())
