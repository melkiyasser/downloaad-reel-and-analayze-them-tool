#!/bin/bash
# ReelKit launcher for macOS and Linux.
# First start: installs everything ReelKit needs into ./.runtime (nothing is installed system-wide).
# Every start: checks for updates once a day, then opens ReelKit in your browser.
set -u
cd "$(dirname "$0")/.." || exit 1
APP="$PWD"
RT="$APP/.runtime"
mkdir -p "$RT"
export UV_INSTALL_DIR="$RT/uv" UV_NO_MODIFY_PATH=1 UV_PYTHON_INSTALL_DIR="$RT/python" \
       UV_CACHE_DIR="$RT/cache" UV_PYTHON_PREFERENCE=only-managed INSTALLER_NO_MODIFY_PATH=1

say()  { printf '  %s\n' "$*"; }
fail() {
  printf '\n  \033[31m✗ %s\033[0m\n' "$*"
  say "Check your internet connection and start ReelKit again."
  say "If it keeps happening, delete the hidden .runtime folder inside the ReelKit folder and retry."
  printf '\n  Press Enter to close this window. '; read -r _; exit 1
}

printf '\n  \033[1mReelKit\033[0m\n  ───────\n'
[ "$(uname)" = "Darwin" ] && xattr -dr com.apple.quarantine "$APP" 2>/dev/null

find_uv() { for p in "$RT/uv/uv" "$RT/uv/bin/uv"; do [ -x "$p" ] && { echo "$p"; return; }; done; }
UV="$(find_uv)"
if [ -z "$UV" ]; then
  say "First start: setting ReelKit up. This takes a few minutes, only this once."
  say "1/3  Getting the installer…"
  if command -v curl >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh >"$RT/uv-install.log" 2>&1
  elif command -v wget >/dev/null 2>&1; then
    wget -qO- https://astral.sh/uv/install.sh | sh >"$RT/uv-install.log" 2>&1
  else
    fail "This computer has neither curl nor wget, so ReelKit can't download its parts."
  fi
  UV="$(find_uv)"
  [ -n "$UV" ] || fail "Couldn't download the installer (details in .runtime/uv-install.log)."
fi
export REELKIT_UV="$UV"

VENV="$RT/venv"
PY="$VENV/bin/python"
if [ ! -x "$PY" ]; then
  say "2/3  Getting Python (private to ReelKit)…"
  "$UV" venv -q --python 3.12 "$VENV" || fail "Couldn't set up Python."
fi

install_deps() {
  want="$(cksum requirements.txt | cut -d' ' -f1)"
  if [ "$(cat "$RT/.deps" 2>/dev/null)" != "$want" ]; then
    say "3/3  Installing the video engine and converter…"
    "$UV" pip install -q --python "$PY" -r requirements.txt || fail "Couldn't install ReelKit's parts."
    echo "$want" > "$RT/.deps"
  fi
}
install_deps

"$PY" -m reelkit.updates --auto
[ $? -eq 10 ] && install_deps

FLAG=""
while true; do
  "$PY" -m reelkit $FLAG
  code=$?
  [ $code -eq 3 ] || break   # 3 = restart after an update
  say "Restarting ReelKit…"
  install_deps
  FLAG="--no-browser"
done
[ $code -eq 0 ] || fail "ReelKit stopped unexpectedly (code $code)."
