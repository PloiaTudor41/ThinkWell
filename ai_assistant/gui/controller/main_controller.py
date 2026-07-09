"""MainController – coordinates the view and model.

For this initial refactor the controller simply constructs the ``MainView`` and
provides a hook for future business‑logic interactions (e.g., loading/saving
settings, handling AI client lifecycle). Existing code continues to work via
the ``gui/app.py`` bootstrap, which now imports ``MainView`` directly.
"""

from ai_assistant.services.settings_service import SettingsService
from ai_assistant.database.database import Database
from ..view.main_view import MainView
from ai_assistant.gui.model.settings_model import SettingsModel
from ai_assistant.gui.model.ai_model import AIModel

class MainController:
    """Simple controller that wires the view to persisted settings.
    """

    def __init__(self, root):
        # Load persisted settings via SettingsModel.
        self.settings_model = SettingsModel()
        # Create the main UI view.
        self.view = MainView(root)
        # Initialise AIModel with any persisted model selection.
        persisted = self.settings_model.get_selected_model()
        self.ai_model = AIModel(model=persisted)
        # Inject the AIModel into the ChatPanel (if present).
        if hasattr(self.view, "chat"):
            self.view.chat.ai_client = self.ai_model
        # Future: add controller logic here.


    def get_view(self):
        return self.view
