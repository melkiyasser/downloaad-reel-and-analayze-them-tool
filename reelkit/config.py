"""Paths and user settings. Settings live in .runtime/ so app updates never touch them."""
import json
import os
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = ROOT / ".runtime"
SETTINGS_FILE = RUNTIME / "settings.json"
VERSION = (ROOT / "VERSION").read_text().strip() if (ROOT / "VERSION").exists() else "0.0.0"
REPO = "melkiyasser/downloaad-reel-and-analayze-them-tool"
BRANCH = "main"

DEFAULTS = {
    "library": str(Path.home() / "Downloads" / "ReelKit"),
    "cookies_browser": "",  # "", chrome, safari, firefox, edge, brave
    "quality": "best",
    "audio_format": "mp3",
}

_lock = threading.Lock()


def load():
    data = dict(DEFAULTS)
    try:
        data.update(json.loads(SETTINGS_FILE.read_text()))
    except (OSError, ValueError):
        pass
    return data


def save(changes):
    with _lock:
        data = load()
        data.update({k: v for k, v in changes.items() if k in DEFAULTS})
        RUNTIME.mkdir(exist_ok=True)
        SETTINGS_FILE.write_text(json.dumps(data, indent=2))
        return data


def library():
    p = Path(os.path.expanduser(load()["library"]))
    p.mkdir(parents=True, exist_ok=True)
    return p


def add_venv_to_path():
    """The launcher installs deno (YouTube needs it) and other tools next to Python."""
    scripts = str(Path(sys.executable).parent)
    if scripts not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = scripts + os.pathsep + os.environ.get("PATH", "")
