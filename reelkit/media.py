"""Everything that talks to yt-dlp and ffmpeg."""
import os
import re
import shutil
import sys
import threading
import time
from pathlib import Path

import yt_dlp

VIDEO_EXT = (".mp4", ".webm", ".mkv", ".mov", ".m4v")
AUDIO_EXT = (".mp3", ".m4a", ".wav", ".opus", ".ogg", ".flac", ".aac")
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def ffmpeg_exe():
    """System ffmpeg if there is one, else the copy that ships inside imageio-ffmpeg."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def ytdlp_version():
    return yt_dlp.version.__version__


def base_opts(settings):
    opts = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True,
            "socket_timeout": 30, "retries": 5, "fragment_retries": 5}
    ff = ffmpeg_exe()
    if ff:
        opts["ffmpeg_location"] = ff
    if settings.get("cookies_browser"):
        opts["cookiesfrombrowser"] = (settings["cookies_browser"],)
    return opts


def error_kind(e):
    """Sort a yt-dlp error into the few cases the page explains differently."""
    low = ANSI.sub("", str(e)).lower()
    if "not a bot" in low or "sign in to confirm" in low:
        return "youtube_bot"
    if any(k in low for k in ("could not copy", "failed to decrypt", "cookie database", "keyring",
                              "operation not permitted", "could not find", "unsupported browser")) \
            and ("cookie" in low or "browser" in low):
        return "cookie_read"
    if any(k in low for k in ("login required", "log in", "logged-in", "private", "age-restricted",
                              "confirm your age", "requested content is not available", "rate-limit")):
        return "login"
    if "http error 429" in low or "too many requests" in low:
        return "slow_down"
    return None


def friendly_error(e):
    msg = ANSI.sub("", str(e)).replace("ERROR: ", "").strip()
    low = msg.lower()
    kind = error_kind(e)
    if kind == "youtube_bot":
        return ("YouTube is asking this internet connection to prove it isn't a robot. It usually clears up "
                "on its own within a few hours. To keep going now, let ReelKit use your browser's YouTube login.")
    if kind == "cookie_read":
        return ("ReelKit couldn't read the login from that browser. Close the browser completely and try again, "
                "or pick another browser (Firefox works best, especially on Windows).")
    if kind == "login":
        return ("This video only opens when you're logged in (private, age-limited or members-only). "
                "Let ReelKit use the login from a browser where you're logged in to that site.")
    if kind == "slow_down":
        return "The site is slowing us down (too many requests). Wait a few minutes and try again."
    if "unsupported url" in low:
        return "This link isn't a video page ReelKit can read. Copy the link of the video itself."
    if "is not a valid url" in low or "no such file" in low:
        return "That doesn't look like a link. It should start with https://"
    if "no video could be found" in low:
        return "There's no video in that post."
    if "ffmpeg" in low and "not found" in low:
        return "The converter (ffmpeg) is missing. Close ReelKit and start it again to reinstall it."
    if "urlopen error" in low or "timed out" in low or "getaddrinfo" in low:
        return "No internet connection, or the site didn't answer. Check your connection and try again."
    return msg.splitlines()[0][:300] if msg else "Something went wrong."


def installed_browsers():
    """Browsers on this computer whose login ReelKit (yt-dlp) can borrow, best choice first."""
    home = Path.home()
    if sys.platform == "darwin":
        apps = Path("/Applications")
        found = {"chrome": apps / "Google Chrome.app", "firefox": apps / "Firefox.app",
                 "brave": apps / "Brave Browser.app", "edge": apps / "Microsoft Edge.app",
                 "opera": apps / "Opera.app", "chromium": apps / "Chromium.app", "safari": apps / "Safari.app"}
    elif os.name == "nt":
        local, roaming = Path(os.environ.get("LOCALAPPDATA", "")), Path(os.environ.get("APPDATA", ""))
        # Firefox first: Chrome, Edge and Brave lock their logins on Windows
        found = {"firefox": roaming / "Mozilla/Firefox/Profiles", "chrome": local / "Google/Chrome/User Data",
                 "edge": local / "Microsoft/Edge/User Data", "brave": local / "BraveSoftware/Brave-Browser/User Data",
                 "opera": roaming / "Opera Software/Opera Stable"}
    else:
        cfg = home / ".config"
        found = {"firefox": home / ".mozilla/firefox", "chrome": cfg / "google-chrome", "chromium": cfg / "chromium",
                 "brave": cfg / "BraveSoftware/Brave-Browser", "edge": cfg / "microsoft-edge", "opera": cfg / "opera"}
        if not found["firefox"].exists() and (home / "snap/firefox/common/.mozilla/firefox").exists():
            found["firefox"] = home / "snap/firefox/common/.mozilla/firefox"
    return [name for name, path in found.items() if path.exists()]


# A link is read once to show the preview; the download reuses that reading for a few minutes.
# Half the requests to the site, which keeps YouTube's robot check away for longer.
_cache, _cache_lock = {}, threading.Lock()
CACHE_SECONDS = 600


def _remember(info, settings, *urls):
    key = settings.get("cookies_browser") or ""
    with _cache_lock:
        for u in urls:
            if u:
                _cache[(u, key)] = (time.time(), info)


def _recall(url, settings):
    with _cache_lock:
        hit = _cache.pop((url, settings.get("cookies_browser") or ""), None)
    return hit[1] if hit and time.time() - hit[0] < CACHE_SECONDS else None


def probe(url, settings):
    """Quick look at a link: title, picture, length, qualities. Playlists list their links."""
    opts = base_opts(settings) | {"skip_download": True, "extract_flat": "in_playlist"}
    with yt_dlp.YoutubeDL(opts) as ydl:
        i = ydl.extract_info(url, download=False)
    if i.get("_type") == "playlist":
        urls = [e.get("url") or e.get("webpage_url") for e in i.get("entries") or []]
        return {"playlist": True, "title": i.get("title"), "count": len(urls),
                "urls": [u for u in urls if u][:500], "site": i.get("extractor_key")}
    _remember(i, settings, url, i.get("webpage_url"))
    formats = i.get("formats") or []
    heights = sorted({f["height"] for f in formats
                      if f.get("height") and f.get("vcodec") not in (None, "none")}, reverse=True)
    has_video = bool(heights) or any(f.get("vcodec") not in (None, "none") for f in formats)
    return {"playlist": False, "id": i.get("id"), "title": i.get("title") or "Untitled",
            "thumbnail": i.get("thumbnail"), "duration": i.get("duration"),
            "uploader": i.get("uploader") or i.get("channel"), "site": i.get("extractor_key"),
            "views": i.get("view_count"), "likes": i.get("like_count"),
            "heights": [h for h in heights if h >= 144], "has_video": has_video,
            "is_live": bool(i.get("is_live")), "url": i.get("webpage_url") or url}


def video_format(quality):
    h = "" if quality in (None, "", "best") else f"[height<={int(quality)}]"
    # H.264 first: plays in QuickTime, Windows, phones and every editor
    return f"bv*{h}[vcodec^=avc1]+ba[ext=m4a]/bv*{h}[ext=mp4]+ba[ext=m4a]/bv*{h}+ba/b{h}/b"


def download(url, library, mode, settings, quality="best", audio_format="mp3",
             on_progress=None, on_stage=None):
    """Download into library/<title [id]>/ and return (info, media_path)."""
    folder_tmpl = str(library / "%(title).70B [%(id)s]")
    opts = base_opts(settings) | {
        "outtmpl": {"default": folder_tmpl + "/%(title).90B.%(ext)s",
                    "thumbnail": folder_tmpl + "/thumbnail.%(ext)s"},
        "writethumbnail": True,
        "progress_hooks": [on_progress] if on_progress else [],
        "postprocessor_hooks": [lambda d: on_stage and d["status"] == "started" and on_stage("converting")],
        "postprocessors": [{"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"}],
    }
    if mode == "video":
        opts["format"] = video_format(quality)
        opts["merge_output_format"] = "mp4"
    else:  # audio
        opts["format"] = "ba/b"
        opts["postprocessors"].append({"key": "FFmpegExtractAudio", "preferredcodec": audio_format,
                                       "preferredquality": "192"})
    with yt_dlp.YoutubeDL(opts) as ydl:
        seen = _recall(url, settings)
        info = None
        if seen:
            try:
                info = ydl.process_ie_result(seen, download=True)
            except yt_dlp.utils.DownloadError:
                info = None  # the preview went stale: read the link again
        if info is None:
            info = ydl.extract_info(url, download=True)
    if info.get("_type") == "playlist":  # should not happen with noplaylist, but be safe
        info = (info.get("entries") or [info])[0]
    req = (info.get("requested_downloads") or [{}])[0]
    path = Path(req.get("filepath") or req.get("_filename") or "")
    if not path.exists():
        raise RuntimeError("The download finished but no file was produced.")
    return info, path
