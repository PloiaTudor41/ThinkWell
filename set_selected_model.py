# Helper script to set the persisted UI model to Gemini

import os
from ai_assistant.database.database import Database
from ai_assistant.services.settings_service import SettingsService

# Ensure .env is loaded (in case you run this directly)
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# The model identifier we want – must match the value in SIDEbar MODEL_MAP
desired_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

# Persist it in the settings DB
db = Database()
settings = SettingsService(db)
settings.set("selected_model", desired_model)
print(f"Persisted selected_model = {desired_model}")
