"""Keeps ReelKit and its video engine (yt-dlp) up to date, with no git, no terminal and no AI.

Run by the launcher before each start:  python -m reelkit.updates --auto
Exit code 10 means the app files changed, so the launcher reinstalls packages before starting.
"""
import filecmp
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from importlib import metadata
from pathlib import Path

from . import config

UA = {"User-Agent": "ReelKit-updater"}
STAMP = config.RUNTIME / "last-update-check"
KEEP = {".runtime", ".git", ".venv"}  # never replaced by an update


def _get(url, timeout=8):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def vtuple(v):
    return tuple(int(x) if x.isdigit() else 0 for x in str(v).replace("-", ".").split("."))


# ---------- yt-dlp ----------
def ytdlp_installed():
    try:
        return metadata.version("yt-dlp")
    except metadata.PackageNotFoundError:
        return None


def ytdlp_latest():
    return json.loads(_get("https://pypi.org/pypi/yt-dlp/json"))["info"]["version"]


def _uv():
    p = os.environ.get("REELKIT_UV") or shutil.which("uv")
    return p if p and Path(p).exists() else None


def pip_install(*args):
    uv = _uv()
    cmd = ([uv, "pip", "install", "--python", sys.executable] if uv
           else [sys.executable, "-m", "pip", "install"]) + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip().splitlines()[-1:] or ["install failed"])


def update_ytdlp():
    pip_install("-U", "yt-dlp[default]")


def install_requirements():
    pip_install("-r", str(config.ROOT / "requirements.txt"))


# ---------- the app itself ----------
def dev_copy():
    """A git checkout belongs to a developer: update it with git, never by overwriting files."""
    return (config.ROOT / ".git").exists()


def app_latest():
    return _get(f"https://raw.githubusercontent.com/{config.REPO}/{config.BRANCH}/VERSION").decode().strip()


def update_app():
    """Download the newest release zip and copy it over this folder (user data is untouched)."""
    if dev_copy():
        raise RuntimeError("This is a developer copy (it has a .git folder). Use git pull instead.")
    data = _get(f"https://codeload.github.com/{config.REPO}/zip/refs/heads/{config.BRANCH}", timeout=60)
    with tempfile.TemporaryDirectory() as tmp:
        zipfile.ZipFile(io.BytesIO(data)).extractall(tmp)
        src = next(Path(tmp).iterdir())  # <repo>-<branch>/
        if not (src / "VERSION").exists() or not (src / "reelkit").is_dir():
            raise RuntimeError("The downloaded update looks incomplete, so nothing was changed.")
        for item in src.iterdir():
            if item.name in KEEP:
                continue
            dest = config.ROOT / item.name
            if item.is_dir():
                shutil.rmtree(dest, ignore_errors=True)
                shutil.copytree(item, dest)
            elif not (dest.exists() and filecmp.cmp(item, dest, shallow=False)):
                # unchanged files are left alone: Windows reads a running .bat as it goes
                shutil.copy2(item, dest)
        for script in list(config.ROOT.glob("*.command")) + list(config.ROOT.glob("*.sh")) + \
                list((config.ROOT / "launcher").glob("*.sh")):
            script.chmod(0o755)
    return (config.ROOT / "VERSION").read_text().strip()


def status(check_online=True):
    out = {"app_version": config.VERSION, "ytdlp_version": ytdlp_installed(), "dev_copy": dev_copy(),
           "app_latest": None, "ytdlp_latest": None, "errors": []}
    if check_online:
        for key, fn in (("app_latest", app_latest), ("ytdlp_latest", ytdlp_latest)):
            try:
                out[key] = fn()
            except Exception as e:
                out["errors"].append(f"{key}: {e.__class__.__name__}")
    out["app_update"] = bool(out["app_latest"] and vtuple(out["app_latest"]) > vtuple(config.VERSION))
    out["ytdlp_update"] = bool(out["ytdlp_latest"] and out["ytdlp_version"]
                               and vtuple(out["ytdlp_latest"]) > vtuple(out["ytdlp_version"]))
    return out


def auto():
    """Once a day: update the app (if it is a downloaded copy) and yt-dlp. Never blocks a start."""
    try:
        if STAMP.exists() and time.time() - STAMP.stat().st_mtime < 20 * 3600:
            return 0
        config.RUNTIME.mkdir(exist_ok=True)
        STAMP.touch()
        s = status()
        code = 0
        if s["app_update"] and not s["dev_copy"]:
            print(f"  Updating ReelKit {s['app_version']} -> {s['app_latest']}...", flush=True)
            update_app()
            code = 10
        if s["ytdlp_update"]:
            print(f"  Updating the video engine (yt-dlp) {s['ytdlp_version']} -> {s['ytdlp_latest']}...", flush=True)
            update_ytdlp()
        return code
    except Exception as e:  # offline or GitHub down: just start the app as it is
        print(f"  (Skipped the update check: {e.__class__.__name__})", flush=True)
        return 0


if __name__ == "__main__":
    sys.exit(auto() if "--auto" in sys.argv else print(json.dumps(status(), indent=2)))
