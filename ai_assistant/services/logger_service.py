"""
services/logger_service.py — Application Logger
Central logging setup. Every module imports the logger from here.
Logs go to both the console and a rotating file in data/logs/.

Usage in any module:
    from services.logger_service import get_logger
    logger = get_logger(__name__)
    logger.info("Something happened")
    logger.error("Something went wrong")
"""

import logging
import os
from logging.handlers import RotatingFileHandler

from config import LOGS_DIR, LOG_LEVEL, LOG_TO_FILE, LOG_MAX_BYTES, LOG_BACKUP_COUNT

# ── Log format ─────────────────────────────────────────────────────────────────
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Track whether the root logger has been set up already
_initialized = False


def setup_logger() -> logging.Logger:
    """
    Configure the root logger.
    Call this ONCE from main.py before anything else.
    Returns the root 'assistant' logger.
    """
    global _initialized
    if _initialized:
        return logging.getLogger("assistant")

    os.makedirs(LOGS_DIR, exist_ok=True)

    logger = logging.getLogger("assistant")
    logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))

    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    # ── Console handler ────────────────────────────────────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.DEBUG)
    logger.addHandler(console_handler)

    # ── File handler (rotating) ────────────────────────────────────────────────
    if LOG_TO_FILE:
        log_file = os.path.join(LOGS_DIR, "assistant.log")
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=LOG_MAX_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(logging.INFO)
        logger.addHandler(file_handler)

    # Prevent log messages from bubbling up to the root Python logger
    logger.propagate = False

    _initialized = True
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a named child logger.
    Call this at the top of every module:
        logger = get_logger(__name__)
    """
    return logging.getLogger(f"assistant.{name}")