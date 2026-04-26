"""
services/ollama_service.py
--------------------------
Wrapper around Ollama local LLM for ExamGap AI fallback.
"""

import json
import time
from typing import Optional

import requests

from config.settings import OLLAMA_BASE_URL, OLLAMA_MODEL, AI_RETRY_COUNT, AI_TIMEOUT_SECONDS
from utils.logger import get_logger

logger = get_logger(__name__)

OLLAMA_API_URL = f"{OLLAMA_BASE_URL}/api/generate"


def call_ollama(prompt: str, system_prompt: str = "") -> Optional[str]:
    """
    Send a prompt to local Ollama and return the text response.
    Returns None on failure.
    """
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "system": system_prompt,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 2048,
        },
    }

    for attempt in range(1, AI_RETRY_COUNT + 2):
        try:
            logger.info("Ollama call attempt %d/%d model=%s", attempt, AI_RETRY_COUNT + 1, OLLAMA_MODEL)
            resp = requests.post(
                OLLAMA_API_URL,
                json=payload,
                timeout=AI_TIMEOUT_SECONDS,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data.get("response", "").strip()
            logger.info("Ollama responded successfully (%d chars)", len(text))
            return text
        except requests.exceptions.ConnectionError:
            logger.warning("Ollama not running or unreachable (attempt %d)", attempt)
            break  # No point retrying if server is down
        except Exception as exc:
            logger.warning("Ollama attempt %d failed: %s", attempt, exc)
            if attempt <= AI_RETRY_COUNT:
                time.sleep(1)

    logger.error("All Ollama attempts failed")
    return None
