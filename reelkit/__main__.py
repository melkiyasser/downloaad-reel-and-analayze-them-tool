"""Start ReelKit:  python -m reelkit [--no-browser] [--port 5055]"""
import json
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser

from . import config

config.add_venv_to_path()


def already_running(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=1.5) as r:
            return json.loads(r.read()).get("app") == "reelkit"
    except Exception:
        return False


def free(port):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # same as the server itself
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def main():
    args = sys.argv[1:]
    first = int(args[args.index("--port") + 1]) if "--port" in args else 5055
    open_browser = "--no-browser" not in args
    port_file = config.RUNTIME / "port"
    if not open_browser and "--port" not in args and port_file.exists():
        # restarting after an update: come back on the same address so the open page reconnects
        first = int(port_file.read_text().strip() or first)
        for _ in range(40):
            if free(first):
                break
            time.sleep(0.25)
    for port in range(first, first + 20):
        if already_running(port):
            print(f"\n  ReelKit is already open at http://127.0.0.1:{port}\n")
            if open_browser:
                webbrowser.open(f"http://127.0.0.1:{port}")
            return 0
        if free(port):
            break
    else:
        print("  No free port found between", first, "and", first + 19)
        return 1

    config.RUNTIME.mkdir(exist_ok=True)
    port_file.write_text(str(port))
    from waitress import serve
    from .server import app

    url = f"http://127.0.0.1:{port}"
    lines = [f"ReelKit {config.VERSION} is running", f"Open  {url}", "",
             "Keep this window open while you use it.", "Close it (or press Ctrl+C) to quit."]
    width = max(len(x) for x in lines) + 4
    print("\n  ┌" + "─" * width + "┐\n" + "".join(f"  │  {x:<{width - 2}}│\n" for x in lines)
          + "  └" + "─" * width + "┘\n", flush=True)
    if open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    serve(app, host="127.0.0.1", port=port, threads=8, ident="ReelKit", _quiet=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
