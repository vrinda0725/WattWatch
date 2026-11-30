"""Serve the generated WattWatch dashboard on the local machine only."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
import argparse
import threading
import webbrowser
import subprocess
import sys

APP = Path(__file__).resolve().parent

class LocalDashboardHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        # Only serve the actual dashboard, not other project content.
        if self.path.split("?", 1)[0] not in ("/", "/dashboard.html"):
            self.send_error(404)
            return
        if self.path.split("?", 1)[0] == "/":
            self.path = "/dashboard.html"
        super().do_GET()

    def do_HEAD(self):
        if self.path.split("?", 1)[0] not in ("/", "/dashboard.html"):
            self.send_error(404)
            return
        if self.path.split("?", 1)[0] == "/":
            self.path = "/dashboard.html"
        super().do_HEAD()

def open_browser(url):
    try:
        if sys.platform == "darwin":
            subprocess.run(["/usr/bin/open", url], check=True)
        else:
            webbrowser.open(url)
    except Exception as exc:
        print(f"Browser did not start automatically ({exc}). Open {url} manually.", flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8501)
    p.add_argument("--no-browser", action="store_true")
    a = p.parse_args()
    if not (APP/"dashboard.html").is_file():
        raise SystemExit("Dashboard missing: run the pipeline first.")
    handler = partial(LocalDashboardHandler, directory=str(APP))
    try:
        server = ThreadingHTTPServer(("127.0.0.1", a.port), handler)
    except OSError:
        if a.port == 0:
            raise
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    with server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print("WattWatch dashboard ready at:", url, flush=True)
        print("Keep this Terminal open. Press Control+C to stop the server.", flush=True)
        if not a.no_browser:
            threading.Timer(0.4, open_browser, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nWattWatch server stopped.", flush=True)

if __name__ == "__main__":
    main()
