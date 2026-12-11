"""The library: one folder per video inside the library folder (default ~/Downloads/ReelKit)."""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import config
from .media import AUDIO_EXT, VIDEO_EXT

INFO = "reelkit.json"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def resolve(name):
    """Folder for an item name, refusing anything outside the library."""
    lib = config.library().resolve()
    p = (lib / name).resolve()
    if p.parent != lib or not p.is_dir():
        raise FileNotFoundError(name)
    return p


def read_info(folder):
    try:
        return json.loads((folder / INFO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_info(folder, changes):
    data = read_info(folder)
    data.update(changes)
    data.setdefault("added", now())
    (folder / INFO).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return data


def meta_from_ytdlp(info, url):
    return {"id": info.get("id"), "title": info.get("title") or "Untitled",
            "url": info.get("webpage_url") or url, "site": info.get("extractor_key"),
            "uploader": info.get("uploader") or info.get("channel"), "duration": info.get("duration"),
            "upload_date": info.get("upload_date"), "views": info.get("view_count"),
            "likes": info.get("like_count"), "comments": info.get("comment_count"),
            "description": (info.get("description") or "")[:1200],
            "music": " · ".join(x for x in (info.get("track"), info.get("artist")) if x) or None}


def files(folder):
    out = {"video": None, "audio": None, "thumbnail": None, "all": []}
    for p in sorted(folder.iterdir()):
        if not p.is_file() or p.name.startswith((".", "_")) or p.name == INFO:
            continue
        ext = p.suffix.lower()
        out["all"].append({"name": p.name, "size": p.stat().st_size})
        if ext in VIDEO_EXT and not out["video"]:
            out["video"] = p.name
        elif ext in AUDIO_EXT and not out["audio"]:
            out["audio"] = p.name
        elif p.name == "thumbnail.jpg":
            out["thumbnail"] = p.name
    return out


def summary(folder):
    info = read_info(folder)
    return {"name": folder.name, "title": info.get("title") or folder.name, "site": info.get("site"),
            "uploader": info.get("uploader"), "duration": info.get("duration"), "added": info.get("added"),
            "url": info.get("url"), "files": files(folder)}


def list_items():
    lib = config.library()
    items = [summary(p) for p in lib.iterdir() if p.is_dir() and (p / INFO).exists()]
    return sorted(items, key=lambda i: i.get("added") or "", reverse=True)


def detail(name):
    folder = resolve(name)
    return summary(folder) | {"info": read_info(folder)}


def trash(name):
    from send2trash import send2trash
    send2trash(str(resolve(name)))


def reveal(path):
    path = Path(path)
    if sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    elif os.name == "nt":
        os.startfile(str(path))  # noqa: S606 - opens Explorer on the user's own folder
    else:
        subprocess.Popen(["xdg-open", str(path)])
