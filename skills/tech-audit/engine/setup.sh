#!/usr/bin/env bash
# Prepares the GetXEO Tech Audit engine. Safe to run again.
# Usage: bash setup.sh
# It copies the engine to ~/getxeo-audit/engine (plugin folders can be read-only)
# and installs the pinned packages there. It never uses sudo.
set -u
SRC="$(cd "$(dirname "$0")" && pwd)"
HOME_DIR="${GETXEO_AUDIT_HOME:-$HOME/getxeo-audit}"
E="$HOME_DIR/engine"
log() { echo "[setup] $*"; }
fail() { echo "FAILED: $*"; exit 1; }

if [ -f "$E/.ready" ] && cmp -s "$SRC/VERSION" "$E/VERSION"; then
  log "READY (already set up) in $E"
  exit 0
fi

command -v python3 >/dev/null || fail "Python 3 is not installed."
command -v node >/dev/null || fail "Node.js 18.20 or newer is not installed. Get it from https://nodejs.org"
command -v npm >/dev/null || fail "npm is not installed. It comes with Node.js from https://nodejs.org"

mkdir -p "$E" "$HOME_DIR/runs"
rm -f "$E/.ready"
if [ "$SRC" != "$E" ]; then
  cp -R "$SRC/." "$E/" || fail "could not copy the engine to $E"
fi
chmod -R u+w "$E"
cd "$E" || fail "could not open $E"

PY=python3
if ! python3 -c "import requests, bs4, lxml, openpyxl" 2>/dev/null; then
  log "installing Python libraries in $E/venv"
  python3 -m venv venv || fail "could not create a Python virtual environment"
  PY="$E/venv/bin/python"
  "$PY" -m pip install -q --disable-pip-version-check -r requirements.txt || fail "could not install the Python libraries"
fi

if [ ! -x node_modules/.bin/lighthouse ]; then
  log "installing Lighthouse"
  npm ci --silent --no-audit --no-fund --ignore-scripts || fail "could not install Lighthouse"
fi

find_chrome() { "$PY" -c "from common import chrome; print(chrome() or '')"; }
CHROME="$(find_chrome)"
if [ -z "$CHROME" ]; then
  log "no Chrome found, downloading Chrome for Testing"
  node_modules/.bin/browsers install chrome@stable --path "$E/chrome" >/dev/null 2>&1
  CHROME="$(find_chrome)"
fi
[ -n "$CHROME" ] || fail "no Chrome or Chromium was found and it could not be downloaded. Install Google Chrome, then try again."

log "testing Chrome"
self_test() {
  echo '<html><body>GetXEO self-test</body></html>' > selftest.html
  rm -f selftest.pdf
  CHROME_PATH="$CHROME" GX_CHROME_FLAGS="$("$PY" -c "import json; from common import CFLAGS; print(json.dumps(CFLAGS))")" \
    node pdf.mjs "$E/selftest.html" "$E/selftest.pdf" >/dev/null 2>&1
  [ -s selftest.pdf ]
}
if ! self_test; then
  # Some Linux containers do not allow Chrome's own sandbox. Never do this on a desktop.
  if [ "$(uname)" = "Linux" ] && { [ -f /.dockerenv ] || [ -f /run/.containerenv ] || [ -n "${CLAUDE_CODE_REMOTE:-}" ]; }; then
    touch .no-chrome-sandbox
  fi
  self_test || fail "Chrome could not create a test PDF."
fi
rm -f selftest.html selftest.pdf
"$PY" -c "import cards, checks, pick, report, run, discover" || fail "the engine scripts could not be loaded"
date > .ready
log "READY in $E (Chrome: $CHROME)"
