"""Everything that talks to yt-dlp and ffmpeg."""
import re
import shutil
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


def friendly_error(e):
    msg = ANSI.sub("", str(e)).replace("ERROR: ", "").strip()
    low = msg.lower()
    if "unsupported url" in low:
        return "This link isn't a video page ReelKit can read. Copy the link of the video itself."
    if "is not a valid url" in low or "no such file" in low:
        return "That doesn't look like a link. It should start with https://"
    if any(k in low for k in ("sign in to confirm", "login required", "log in", "cookies", "rate-limit",
                              "requested content is not available", "private")):
        return ("The site wants you to be logged in for this one. Open the Desk tab, pick the browser "
                "where you're logged in to that site, and try again. " + f"(Details: {msg[:160]})")
    if "ffmpeg" in low and "not found" in low:
        return "The converter (ffmpeg) is missing. Close ReelKit and start it again to reinstall it."
    if "http error 429" in low or "too many requests" in low:
        return "The site is slowing us down (too many requests). Wait a few minutes and try again."
    if "urlopen error" in low or "timed out" in low or "getaddrinfo" in low:
        return "No internet connection, or the site didn't answer. Check your connection and try again."
    return msg.splitlines()[0][:300] if msg else "Something went wrong."


def probe(url, settings):
    """Quick look at a link: title, picture, length, qualities. Playlists list their links."""
    opts = base_opts(settings) | {"skip_download": True, "extract_flat": "in_playlist"}
    with yt_dlp.YoutubeDL(opts) as ydl:
        i = ydl.extract_info(url, download=False)
    if i.get("_type") == "playlist":
        urls = [e.get("url") or e.get("webpage_url") for e in i.get("entries") or []]
        return {"playlist": True, "title": i.get("title"), "count": len(urls),
                "urls": [u for u in urls if u][:500], "site": i.get("extractor_key")}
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
        info = ydl.extract_info(url, download=True)
    if info.get("_type") == "playlist":  # should not happen with noplaylist, but be safe
        info = (info.get("entries") or [info])[0]
    req = (info.get("requested_downloads") or [{}])[0]
    path = Path(req.get("filepath") or req.get("_filename") or "")
    if not path.exists():
        raise RuntimeError("The download finished but no file was produced.")
    return info, path
