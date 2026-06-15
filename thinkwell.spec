# PyInstaller spec for ThinkWell AI Assistant
# This bundles the GUI entry point (ai_assistant.gui.app) into a single
# Windows executable.

block_cipher = None

a = Analysis(
    ['ai_assistant/gui/app.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('ai_assistant/gui/themes.py', 'ai_assistant/gui'),
        ('ai_assistant/gui/*.png', 'ai_assistant/gui'),  # if any icons exist
    ],
    hiddenimports=['customtkinter', 'asyncio'],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='ThinkWell',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    name='ThinkWell')
