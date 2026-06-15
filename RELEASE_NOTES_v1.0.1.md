# ThinkWell v1.0.1 – Draft Release

## Highlights
- Fully functional UI (ChatPanel, Theme toggle, Model selector).
- Packaging with PyInstaller – Windows `ThinkWell.exe` built and located in `dist/`.
- Comprehensive unit test suite (AI client, memory manager, pomodoro timer).
- Security pipeline: Bandit, Safety, Semgrep (custom rule for `eval`).
- CI workflow runs on every push and nightly.

## Installation
1. Download `ThinkWell.exe` from the release assets.
2. Run the executable – no installation required.

## Known Issues
- UI integration tests are currently placeholders (requires full headless Qt setup).
- No real Claude API integration yet – dummy client returns placeholder text.

## Security
See `SECURITY.md` for vulnerability reporting guidelines.
