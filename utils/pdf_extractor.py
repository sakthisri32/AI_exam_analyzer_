"""
utils/pdf_extractor.py
-----------------------
Extract text from PDF files using pdfplumber (primary) and PyMuPDF (fallback).
Falls back to OCR if text extraction yields empty results (scanned PDFs).
"""

import io
from typing import Optional

from utils.logger import get_logger

logger = get_logger(__name__)


def _extract_with_pdfplumber(pdf_bytes: bytes) -> str:
    """Extract text using pdfplumber – best for digital PDFs."""
    try:
        import pdfplumber
        text_parts = []
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text() or ""
                text_parts.append(page_text)
                logger.debug("pdfplumber page %d: %d chars", i + 1, len(page_text))
        return "\n".join(text_parts).strip()
    except ImportError:
        logger.warning("pdfplumber not installed")
        return ""
    except Exception as exc:
        logger.warning("pdfplumber failed: %s", exc)
        return ""


def _extract_with_pymupdf(pdf_bytes: bytes) -> str:
    """Extract text using PyMuPDF – fast alternative."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        text_parts = []
        for i, page in enumerate(doc):
            page_text = page.get_text("text")
            text_parts.append(page_text)
            logger.debug("PyMuPDF page %d: %d chars", i + 1, len(page_text))
        doc.close()
        return "\n".join(text_parts).strip()
    except ImportError:
        logger.warning("PyMuPDF not installed")
        return ""
    except Exception as exc:
        logger.warning("PyMuPDF failed: %s", exc)
        return ""


def _ocr_pdf_pages(pdf_bytes: bytes) -> str:
    """Convert PDF pages to images and OCR each page (for scanned PDFs)."""
    try:
        import fitz
        from utils.ocr_processor import extract_text_from_image

        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        all_text = []
        for i, page in enumerate(doc):
            mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better OCR
            pix = page.get_pixmap(matrix=mat)
            img_bytes = pix.tobytes("png")
            ocr_text = extract_text_from_image(img_bytes)
            all_text.append(ocr_text)
            logger.info("OCR on PDF page %d: %d chars", i + 1, len(ocr_text))
        doc.close()
        return "\n\n".join(all_text).strip()
    except Exception as exc:
        logger.error("PDF OCR failed: %s", exc)
        return ""


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """
    Main entry point for PDF text extraction.
    Strategy:
      1. pdfplumber
      2. PyMuPDF
      3. OCR (for scanned PDFs)
    """
    logger.info("Starting PDF text extraction (%d bytes)", len(pdf_bytes))

    # Try pdfplumber
    text = _extract_with_pdfplumber(pdf_bytes)
    if len(text) > 50:
        logger.info("PDF extracted via pdfplumber: %d chars", len(text))
        return text

    # Try PyMuPDF
    text = _extract_with_pymupdf(pdf_bytes)
    if len(text) > 50:
        logger.info("PDF extracted via PyMuPDF: %d chars", len(text))
        return text

    # Scanned PDF – fall back to OCR
    logger.warning("Text extraction yielded <50 chars – attempting OCR on PDF pages")
    text = _ocr_pdf_pages(pdf_bytes)
    if text:
        logger.info("PDF extracted via OCR: %d chars", len(text))
        return text

    logger.error("All PDF extraction methods failed")
    return "[PDF extraction failed – no readable text found]"
