#!/usr/bin/env python3
"""Code signing helper for macOS .app bundles.

The script is intended to be run in the GitHub Actions macOS job after the
`.app` bundle has been built. It reads the environment variable ``CODE_SIGN_IDENTITY``
(which should contain the signing certificate identifier) and executes:

    codesign --force --sign "$CODE_SIGN_IDENTITY" --options runtime "<app_path>"

If the variable is not set the script exits with status 0 (no signing).
"""
import os
import subprocess
import sys
import pathlib

def main():
    identity = os.getenv("CODE_SIGN_IDENTITY")
    if not identity:
        print("CODE_SIGN_IDENTITY not set – skipping code signing.")
        sys.exit(0)
    # Locate the .app bundle in the dist directory.
    dist_dir = pathlib.Path(__file__).resolve().parents[2] / "dist"
    apps = list(dist_dir.glob("*.app"))
    if not apps:
        print("No .app bundle found in dist/.")
        sys.exit(1)
    app_path = apps[0]
    print(f"Signing {app_path} with identity {identity} ...")
    result = subprocess.run(["codesign", "--force", "--sign", identity, "--options", "runtime", str(app_path)], capture_output=True, text=True)
    if result.returncode != 0:
        print("codesign failed:")
        print(result.stderr)
        sys.exit(result.returncode)
    print("Code signing completed successfully.")

if __name__ == "__main__":
    main()
