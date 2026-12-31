"""Template management dialog for ThinkWell AI Assistant.

Provides a modal dialog for creating, editing, and deleting custom prompt templates.
"""

import customtkinter as ctk
from typing import Optional, Dict, Any
from ai_assistant.features.custom_template_manager import CustomTemplateManager
from ai_assistant.features.prompt_templates import PromptTemplate


class TemplateManagerDialog(ctk.CTkToplevel):
    """Modal dialog for managing custom prompt templates."""

    def __init__(self, master):
        super().__init__(master)
        self.title("Manage Templates")
        self.geometry("500x400")
        self.resizable(False, False)

        # Make it modal
        self.transient(master)
        self.grab_set()

        self.template_manager = CustomTemplateManager()
        self.selected_template: Optional[str] = None

        self._build_ui()
        self._refresh_template_list()

        # Center the dialog
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() // 2) - (self.winfo_width() // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")

    def _build_ui(self):
        """Build the user interface."""
        # Main layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header_frame = ctk.CTkFrame(self)
        header_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        header_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header_frame,
            text="Manage Custom Templates",
            font=ctk.CTkFont(size=16, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=10)

        # Template list and buttons
        main_frame = ctk.CTkFrame(self)
        main_frame.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(0, weight=1)

        # Template listbox (using CTkScrollableFrame + buttons for simplicity)
        list_frame = ctk.CTkFrame(main_frame)
        list_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(1, weight=1)

        # List header
        ctk.CTkLabel(
            list_frame,
            text="Custom Templates:",
            font=ctk.CTkFont(size=12, weight="bold")
        ).grid(row=0, column=0, padx=10, pady=(10, 5), sticky="w")

        # Scrollable frame for templates
        self.templates_frame = ctk.CTkScrollableFrame(list_frame)
        self.templates_frame.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.templates_frame.grid_columnconfigure(0, weight=1)

        # Button frame
        button_frame = ctk.CTkFrame(list_frame)
        button_frame.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="ew")
        button_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.add_button = ctk.CTkButton(
            button_frame,
            text="Add",
            command=self._add_template
        )
        self.add_button.grid(row=0, column=0, padx=5, pady=5, sticky="ew")

        self.edit_button = ctk.CTkButton(
            button_frame,
            text="Edit",
            command=self._edit_template,
            state="disabled"
        )
        self.edit_button.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        self.delete_button = ctk.CTkButton(
            button_frame,
            text="Delete",
            command=self._delete_template,
            state="disabled",
            fg_color="#D32F2F",
            hover_color="#B71C1C"
        )
        self.delete_button.grid(row=0, column=2, padx=5, pady=5, sticky="ew")

        # Form frame for add/edit
        form_frame = ctk.CTkFrame(main_frame)
        form_frame.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")
        form_frame.grid_columnconfigure(1, weight=1)

        # Form fields
        ctk.CTkLabel(form_frame, text="Name:").grid(row=0, column=0, padx=10, pady=(10, 5), sticky="w")
        self.name_entry = ctk.CTkEntry(form_frame, placeholder_text="Template name")
        self.name_entry.grid(row=0, column=1, padx=10, pady=(10, 5), sticky="ew")

        ctk.CTkLabel(form_frame, text="Prefix:").grid(row=1, column=0, padx=10, pady=5, sticky="w")
        self.prefix_text = ctk.CTkTextbox(form_frame, height=60)
        self.prefix_text.grid(row=1, column=1, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(form_frame, text="System Instruction (optional):").grid(row=2, column=0, padx=10, pady=5, sticky="w")
        self.system_text = ctk.CTkTextbox(form_frame, height=60)
        self.system_text.grid(row=2, column=1, padx=10, pady=5, sticky="ew")

        # Form buttons
        form_button_frame = ctk.CTkFrame(form_frame)
        form_button_frame.grid(row=3, column=0, columnspan=2, padx=10, pady=10, sticky="ew")
        form_button_frame.grid_columnconfigure((0, 1), weight=1)

        self.save_button = ctk.CTkButton(
            form_button_frame,
            text="Save",
            command=self._save_template
        )
        self.save_button.grid(row=0, column=0, padx=5, pady=5, sticky="ew")

        self.cancel_button = ctk.CTkButton(
            form_button_frame,
            text="Cancel",
            command=self._cancel_edit,
            fg_color="gray",
            hover_color="darkgray"
        )
        self.cancel_button.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        # Initially hide form
        form_frame.grid_remove()
        self.form_frame = form_frame

    def _refresh_template_list(self):
        """Refresh the template list display."""
        # Clear existing widgets
        for widget in self.templates_frame.winfo_children():
            widget.destroy()

        # Get custom templates only
        custom_templates = self.template_manager.load_custom_templates()

        for i, template_dict in enumerate(custom_templates):
            name = template_dict.get("name", "Unnamed")

            template_frame = ctk.CTkFrame(self.templates_frame)
            template_frame.grid(row=i, column=0, padx=5, pady=2, sticky="ew")
            template_frame.grid_columnconfigure(0, weight=1)

            # Template name label
            name_label = ctk.CTkLabel(
                template_frame,
                text=name,
                anchor="w"
            )
            name_label.grid(row=0, column=0, padx=10, pady=5, sticky="ew")

            # Select button
            select_btn = ctk.CTkButton(
                template_frame,
                text="Select",
                width=60,
                command=lambda n=name: self._select_template(n)
            )
            select_btn.grid(row=0, column=1, padx=5, pady=5)

    def _select_template(self, name: str):
        """Select a template for editing/deleting."""
        self.selected_template = name
        self.edit_button.configure(state="normal")
        self.delete_button.configure(state="normal")

        # Load template data into form for editing
        custom_templates = self.template_manager.load_custom_templates()
        for template_dict in custom_templates:
            if template_dict.get("name") == name:
                self.name_entry.delete(0, "end")
                self.name_entry.insert(0, template_dict.get("name", ""))
                self.prefix_text.delete("1.0", "end")
                self.prefix_text.insert("1.0", template_dict.get("prefix", ""))
                self.system_text.delete("1.0", "end")
                self.system_text.insert("1.0", template_dict.get("system", ""))
                break

        # Show form
        self.form_frame.grid()

    def _add_template(self):
        """Clear form to add a new template."""
        # Clear form
        self.name_entry.delete(0, "end")
        self.prefix_text.delete("1.0", "end")
        self.system_text.delete("1.0", "end")
        self.selected_template = None
        self.edit_button.configure(state="disabled")
        self.delete_button.configure(state="disabled")

        # Show form
        self.form_frame.grid()
        self.name_entry.focus()

    def _edit_template(self):
        """Edit the selected template."""
        if self.selected_template:
            self.form_frame.grid()
            self.name_entry.focus()

    def _delete_template(self):
        """Delete the selected template."""
        if self.selected_template:
            # Load existing templates
            custom_templates = self.template_manager.load_custom_templates()
            # Remove the selected template
            custom_templates = [t for t in custom_templates if t.get("name") != self.selected_template]
            # Save updated list
            self.template_manager.save_custom_templates(custom_templates)

            self._refresh_template_list()
            self._cancel_edit()

    def _save_template(self):
        """Save the template (add new or update existing)."""
        name = self.name_entry.get().strip()
        prefix = self.prefix_text.get("1.0", "end-1c")
        system = self.system_text.get("1.0", "end-1c")

        # Basic validation
        if not name:
            # Show error - in real implementation would use CTkMessagebox or similar
            print("Template name cannot be empty")
            return

        if not prefix:
            print("Template prefix cannot be empty")
            return

        # Load existing templates
        custom_templates = self.template_manager.load_custom_templates()

        # Remove if updating existing
        if self.selected_template:
            custom_templates = [t for t in custom_templates if t.get("name") != self.selected_template]

        # Add/update template
        custom_templates.append({
            "name": name,
            "prefix": prefix,
            "system": system
        })

        # Save and refresh
        self.template_manager.save_custom_templates(custom_templates)
        self._refresh_template_list()
        self._cancel_edit()

    def _cancel_edit(self):
        """Hide form and clear selection."""
        self.form_frame.grid_remove()
        self.selected_template = None
        self.edit_button.configure(state="disabled")
        self.delete_button.configure(state="disabled")