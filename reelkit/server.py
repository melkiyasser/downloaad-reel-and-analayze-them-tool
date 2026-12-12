"""The local web server. Only this computer can reach it (127.0.0.1)."""
import os
import shutil
import sys
import threading
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_file, send_from_directory

from . import config, jobs, library, media, updates

WEB = Path(__file__).parent / "web"
RESTART = 3  # exit code that tells the launcher to reinstall packages and start again
app = Flask(__name__, static_folder=None)


@app.before_request
def guard():
    # Block other websites from driving this app: right host, and a custom header on every change.
    host = (request.host or "").split(":")[0]
    if host not in ("127.0.0.1", "localhost"):
        abort(403)
    if request.method not in ("GET", "HEAD") and request.headers.get("X-ReelKit") != "1":
        abort(403)


def body():
    return request.get_json(silent=True) or {}


def fail(msg, code=400):
    return jsonify(error=msg), code


def exit_soon(code):
    threading.Timer(0.6, lambda: os._exit(code)).start()


# ---------- page ----------
@app.get("/")
def index():
    return send_from_directory(WEB, "index.html", max_age=0)


@app.get("/web/<path:name>")
def web(name):
    return send_from_directory(WEB, name, max_age=0)


@app.get("/api/ping")
def ping():
    return jsonify(app="reelkit", version=config.VERSION)


# ---------- grabbing ----------
@app.post("/api/probe")
def probe():
    url = (body().get("url") or "").strip()
    if not url:
        return fail("Paste a link first.")
    try:
        return jsonify(media.probe(url, config.load()))
    except Exception as e:
        return jsonify(error=media.friendly_error(e), kind=media.error_kind(e),
                       browser=config.load().get("cookies_browser") or ""), 400


@app.post("/api/jobs")
def new_jobs():
    b = body()
    urls = [u.strip() for u in b.get("urls") or [] if isinstance(u, str) and u.strip().startswith("http")]
    if not urls:
        return fail("Paste at least one link that starts with https://")
    if b.get("mode") not in ("video", "audio"):
        return fail("Choose Video or Audio.")
    opts = {k: b.get(k) for k in ("mode", "quality", "audio_format")}
    if opts["audio_format"] not in ("mp3", "m4a", "wav"):
        opts["audio_format"] = "mp3"
    return jsonify(ids=jobs.add(urls, opts))


@app.get("/api/jobs")
def list_jobs():
    return jsonify(jobs.all_jobs())


@app.post("/api/jobs/<jid>/cancel")
def cancel_job(jid):
    jobs.cancel(jid)
    return jsonify(ok=True)


@app.post("/api/jobs/clear")
def clear_jobs():
    jobs.clear_finished()
    return jsonify(ok=True)


# ---------- library ----------
@app.get("/api/library")
def items():
    return jsonify(items=library.list_items(), folder=str(config.library()))


@app.get("/api/library/<path:name>")
def item(name):
    try:
        return jsonify(library.detail(name))
    except FileNotFoundError:
        return fail("This item is gone from the library folder.", 404)


@app.delete("/api/library/<path:name>")
def delete_item(name):
    try:
        library.trash(name)
    except FileNotFoundError:
        pass
    except Exception as e:
        return fail(f"Couldn't move it to the trash: {e}")
    return jsonify(ok=True)


@app.post("/api/library/<path:name>/reveal")
def reveal(name):
    try:
        library.reveal(library.resolve(name))
    except FileNotFoundError:
        return fail("This item is gone from the library folder.", 404)
    return jsonify(ok=True)


@app.post("/api/open-library")
def open_library():
    library.reveal(config.library())
    return jsonify(ok=True)


@app.get("/media/<path:name>/<path:filename>")
def media_file(name, filename):
    try:
        folder = library.resolve(name)
    except FileNotFoundError:
        abort(404)
    path = (folder / filename).resolve()
    if path.parent != folder or not path.is_file():
        abort(404)
    return send_file(path, conditional=True, as_attachment=request.args.get("save") == "1",
                     download_name=path.name)


# ---------- system ----------
@app.get("/api/system")
def system():
    ff = media.ffmpeg_exe()
    return jsonify(updates.status(check_online=False) | {
        "settings": config.load(), "library": str(config.library()),
        "ffmpeg": "built in" if ff and ".runtime" in ff else ("on this computer" if ff else None),
        "deno": bool(shutil.which("deno")), "busy": jobs.busy()})


@app.get("/api/browsers")
def browsers():
    return jsonify(browsers=media.installed_browsers(), current=config.load().get("cookies_browser") or "",
                   platform="mac" if sys.platform == "darwin" else "windows" if os.name == "nt" else "linux")


@app.get("/api/system/check")
def check():
    return jsonify(updates.status(check_online=True))


@app.post("/api/settings")
def settings():
    b = body()
    if "library" in b:
        p = Path(os.path.expanduser(str(b["library"]).strip() or config.DEFAULTS["library"]))
        try:
            p.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            return fail(f"Can't use that folder: {e.strerror}")
        b["library"] = str(p)
    if b.get("cookies_browser") not in (None, "", "chrome", "safari", "firefox", "edge", "brave", "opera", "chromium"):
        return fail("Unknown browser.")
    return jsonify(config.save(b))


@app.post("/api/system/update-ytdlp")
def update_ytdlp():
    if jobs.busy():
        return fail("Wait until the downloads in progress are finished.")
    try:
        updates.update_ytdlp()
    except Exception as e:
        return fail(f"The update failed: {e}")
    exit_soon(RESTART)
    return jsonify(ok=True, restarting=True)


@app.post("/api/system/update-app")
def update_app():
    if jobs.busy():
        return fail("Wait until the downloads in progress are finished.")
    try:
        version = updates.update_app()
    except Exception as e:
        return fail(f"The update failed: {e}")
    exit_soon(RESTART)
    return jsonify(ok=True, version=version, restarting=True)


@app.post("/api/quit")
def quit_app():
    exit_soon(0)
    return jsonify(ok=True)
