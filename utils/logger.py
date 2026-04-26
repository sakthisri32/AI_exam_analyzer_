"""
utils/logger.py
---------------
Centralised logging setup for ExamGap AI.
All modules import get_logger() from here.
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from config.settings import LOG_FILE, LOG_LEVEL, LOG_FOLDER

# Ensure log directory exists
os.makedirs(LOG_FOLDER, exist_ok=True)

# Map string level to logging constant
_LEVEL_MAP = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}
_level = _LEVEL_MAP.get(LOG_LEVEL.upper(), logging.INFO)

# Format: timestamp | level | module | message
_FORMATTER = logging.Formatter(
    fmt="%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def _build_handler_file() -> RotatingFileHandler:
    """Rotating file handler – keeps last 5 MB × 3 files."""
    handler = RotatingFileHandler(
        LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(_FORMATTER)
    return handler


def _build_handler_console() -> logging.StreamHandler:
    """Console handler."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_FORMATTER)
    return handler


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger with file + console handlers.
    Call this at the top of every module:
        logger = get_logger(__name__)
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        # Already configured – avoid duplicate handlers
        return logger

    logger.setLevel(_level)
    logger.addHandler(_build_handler_file())
    logger.addHandler(_build_handler_console())
    logger.propagate = False
    return logger
