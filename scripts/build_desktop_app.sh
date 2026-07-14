#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

cd "$ROOT_DIR"

export PYINSTALLER_CONFIG_DIR="${PYINSTALLER_CONFIG_DIR:-$ROOT_DIR/build/pyinstaller_config}"
mkdir -p "$PYINSTALLER_CONFIG_DIR"

if ! "$PYTHON_BIN" -c "import PyInstaller" >/dev/null 2>&1; then
  echo "PyInstaller is not installed. Run: pip install -r requirements-desktop.txt" >&2
  exit 1
fi

if [[ -z "${ASL_PLATFORM_TOOLS_DIR:-}" ]]; then
  ADB_BIN="$(command -v adb || true)"
  if [[ -n "$ADB_BIN" ]]; then
    export ASL_PLATFORM_TOOLS_DIR="$(cd "$(dirname "$ADB_BIN")" && pwd)"
  fi
fi

if [[ -n "${ASL_PLATFORM_TOOLS_DIR:-}" ]]; then
  echo "Bundling Android platform-tools from: $ASL_PLATFORM_TOOLS_DIR"
else
  echo "Warning: adb was not found; the desktop bundle will require adb from a runtime SDK or PATH." >&2
fi

"$PYTHON_BIN" -m PyInstaller --noconfirm packaging/pyinstaller/AndroidStabilityLab.spec

echo "Desktop bundle written to: $ROOT_DIR/dist/AndroidStabilityLab"
case "$(uname -s)" in
  Darwin)
    if [[ -d "$ROOT_DIR/dist/AndroidStabilityLab.app" ]]; then
      echo "macOS app bundle written to: $ROOT_DIR/dist/AndroidStabilityLab.app"
    fi
    ;;
  MINGW*|MSYS*|CYGWIN*)
    echo "Windows executable: $ROOT_DIR/dist/AndroidStabilityLab/AndroidStabilityLab.exe"
    ;;
  *)
    echo "Executable: $ROOT_DIR/dist/AndroidStabilityLab/AndroidStabilityLab"
    ;;
esac
