# List available Gemini models using the (deprecated) google-generativeai SDK
import os
import sys

# Make sure the project root is on the import path (same as other scripts)
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Load the SDK
import google.generativeai as genai

# Use the key you provided – replace with your actual key if needed
api_key = os.getenv("GEMINI_API_KEY") or "AIzaSyAw6UYyJZcKYfSz2DRau0oetJ5lLSPRTYI"
genai.configure(api_key=api_key)

# List models (may raise if API disabled)
try:
    models = genai.list_models()
    for m in models:
        print(m.name, "\t", m.version, "\t", m.base_model_id)
except Exception as e:
    print("Error listing models:", e)
