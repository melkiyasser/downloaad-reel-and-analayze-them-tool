"""A simple queue: one job at a time, in order, so sites don't rate-limit you."""
import queue
import threading
import time
import uuid

from . import config, library, media

STAGES = {
    "queued": "Waiting in line",
    "fetching": "Reading the link",
    "downloading": "Downloading",
    "converting": "Converting",
    "done": "Done",
    "error": "Failed",
    "cancelled": "Cancelled",
}

_jobs = {}
_order = []
_q = queue.Queue()
_lock = threading.Lock()


class Stop(Exception):
    pass


def _human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def add(urls, options):
    ids = []
    with _lock:
        for url in urls:
            jid = uuid.uuid4().hex[:10]
            _jobs[jid] = {"id": jid, "url": url, "options": dict(options), "item": None,
                          "status": "queued", "label": STAGES["queued"], "percent": None,
                          "title": None, "thumbnail": None, "detail": "", "error": None, "kind": None,
                          "created": time.time(), "cancel": False}
            _order.append(jid)
            ids.append(jid)
            _q.put(jid)
    return ids


def public(job):
    return {k: v for k, v in job.items() if k != "cancel"}


def all_jobs():
    with _lock:
        return [public(_jobs[j]) for j in reversed(_order[-60:])]


def cancel(jid):
    job = _jobs.get(jid)
    if job and job["status"] not in ("done", "error", "cancelled"):
        job["cancel"] = True
        if job["status"] == "queued":
            _set(job, "cancelled")


def clear_finished():
    with _lock:
        for jid in [j for j in _order if _jobs[j]["status"] in ("done", "error", "cancelled")]:
            _order.remove(jid)
            _jobs.pop(jid, None)


def busy():
    return any(j["status"] not in ("done", "error", "cancelled") for j in _jobs.values())


def _set(job, status, **extra):
    job.update(status=status, label=STAGES.get(status, status), **extra)


def _run(job):
    opts, settings = job["options"], config.load()
    lib = config.library()
    mode = opts.get("mode", "video")

    def check():
        if job["cancel"]:
            raise Stop()

    def on_progress(d):
        check()
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            part = "audio" if (d.get("info_dict") or {}).get("vcodec") == "none" and mode == "video" else ""
            bits = [f"{_human(done)} of {_human(total)}" if total else _human(done)]
            if d.get("speed"):
                bits.append(f"{_human(d['speed'])}/s")
            if d.get("eta"):
                bits.append(f"{int(d['eta'])}s left")
            _set(job, "downloading", percent=round(done / total * 100, 1) if total else None,
                 detail=(part + " · " if part else "") + " · ".join(bits))
        elif d["status"] == "finished":
            job["percent"] = 100

    _set(job, "fetching")
    info_raw, path = media.download(job["url"], lib, mode, settings, opts.get("quality", "best"),
                                    opts.get("audio_format", "mp3"), on_progress,
                                    lambda s: (check(), _set(job, s, percent=None, detail="")))
    info = library.write_info(path.parent, library.meta_from_ytdlp(info_raw, job["url"]))
    job.update(title=info["title"], item=path.parent.name)
    _set(job, "done", percent=100, detail="")


def _worker():
    while True:
        jid = _q.get()
        job = _jobs.get(jid)
        if not job or job["status"] == "cancelled":
            continue
        try:
            _run(job)
        except Stop:
            _set(job, "cancelled", percent=None, detail="")
        except Exception as e:  # report every failure on the card instead of crashing the queue
            if job["cancel"]:
                _set(job, "cancelled", percent=None, detail="")
            else:
                _set(job, "error", percent=None, detail="", error=media.friendly_error(e),
                     kind=media.error_kind(e))


threading.Thread(target=_worker, daemon=True, name="reelkit-jobs").start()
