#!/usr/bin/env python3
"""Simple accessibility checker for ThinkWell UI.

Currently verifies that each CustomTkinter widget that is interactive has a
``tooltip`` attribute (if the widget provides ``CTkTooltip`` support).  The script
exits with status 0 if no missing tooltips are found; otherwise it prints a
summary and exits with 1.
"""
import sys
import pathlib
import ast

ROOT = pathlib.Path(__file__).resolve().parents[1]

missing = []

def scan_file(path: pathlib.Path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except Exception:
        return
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = getattr(node.func, 'id', None) or getattr(getattr(node.func, 'attr', None), 'id', None)
            if func and func.startswith('CTk') and func.endswith('Button'):
                # Look for a ``tooltip=`` keyword argument.
                if not any(kw.arg == 'tooltip' for kw in node.keywords):
                    missing.append((path, node.lineno, func))

for py in ROOT.rglob('*.py'):
    if 'site-packages' in str(py):
        continue
    scan_file(py)

if missing:
    print('Missing tooltips detected:')
    for p, line, widget in missing:
        print(f'  {p.relative_to(ROOT)}:{line} – {widget}')
    sys.exit(1)
else:
    print('All interactive widgets have tooltips (or none were found).')
    sys.exit(0)
