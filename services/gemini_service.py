"""
services/gemini_service.py
--------------------------
Wrapper around Google Gemini API for ExamGap AI.
"""

import json
import time
from typing import Any, Dict, Optional

from config.settings import GEMINI_API_KEY, AI_RETRY_COUNT, AI_TIMEOUT_SECONDS
from utils.logger import get_logger

logger = get_logger(__name__)


def _import_gemini():
    """Lazy import to avoid crash if library missing."""
    try:
        import google.generativeai as genai
        return genai
    except ImportError:
        logger.error("google-generativeai not installed")
        return None


def call_gemini(prompt: str, system_prompt: str = "") -> Optional[str]:
    """
    Send a prompt to Gemini and return the text response.
    Returns None on failure.
    """
    if not GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY not set – skipping Gemini")
        return None

    genai = _import_gemini()
    if genai is None:
        return None

    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel(
        model_name="gemini-1.5-flash",
        system_instruction=system_prompt if system_prompt else None,
    )

    full_prompt = prompt

    for attempt in range(1, AI_RETRY_COUNT + 2):
        try:
            logger.info("Gemini call attempt %d/%d", attempt, AI_RETRY_COUNT + 1)
            response = model.generate_content(
                full_prompt,
                generation_config=genai.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=2048,
                ),
                request_options={"timeout": AI_TIMEOUT_SECONDS},
            )
            text = response.text.strip()
            logger.info("Gemini responded successfully (%d chars)", len(text))
            return text
        except Exception as exc:
            logger.warning("Gemini attempt %d failed: %s", attempt, exc)
            if attempt <= AI_RETRY_COUNT:
                time.sleep(2)

    logger.error("All Gemini attempts failed")
    return None
