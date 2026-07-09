import os

class Config:
    # AI Settings
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
    ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    # UI Settingspython -m ai_assistant.gui.app
    THEME = "dark"
    COLOR_THEME = "blue"
    # Database Settings
    DATABASE_NAME = "assistant.db"
    # Paths
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = os.path.join(BASE_DIR, "data")
    # Token pricing for cost estimation (cost per 1,000 tokens in USD)
    TOKEN_PRICING = {
        "gpt-3.5-turbo": 0.0005,
        "gpt-4o": 0.0030,
        "claude-3-5-sonnet-20241022": 0.0030,
    }

# Module-level shortcuts for legacy imports
BASE_DIR = Config.BASE_DIR
DATA_DIR = Config.DATA_DIR
ANTHROPIC_MODEL = Config.ANTHROPIC_MODEL

# Logging configuration constants used by services/logger_service.py
LOGS_DIR = os.path.join(BASE_DIR, "data", "logs")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")  # INFO, DEBUG, WARNING, ERROR
LOG_TO_FILE = os.getenv("LOG_TO_FILE", "true").lower() in ("1", "true", "yes")
LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", "1048576"))  # 1 MiB default
LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", "5"))
