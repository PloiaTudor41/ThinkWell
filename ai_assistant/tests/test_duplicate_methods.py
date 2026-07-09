import pathlib

def _count_definition(file_path: pathlib.Path, name: str) -> int:
    return file_path.read_text().count(f"def {name}(")

def test_chat_panel_no_duplicate_set_model():
    file = pathlib.Path(__file__).parents[2] / "gui" / "chat_panel.py"
    assert _count_definition(file, "set_model") == 1, "Duplicate set_model definitions remain"

def test_sidebar_no_duplicate_clear_conversation():
    file = pathlib.Path(__file__).parents[2] / "gui" / "sidebar.py"
    assert _count_definition(file, "_clear_conversation") == 1, "Duplicate _clear_conversation definitions remain"
