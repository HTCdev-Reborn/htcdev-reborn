#!/usr/bin/env python3
import http.server
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent / "archive/revival"
PAGE_404 = ROOT / "404.html"


class RebornHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_error(self, code, message=None, explain=None):
        if code == 404 and PAGE_404.exists():
            body = PAGE_404.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().send_error(code, message, explain)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), RebornHandler)
    print(f"Serving HTCdev Reborn (with custom 404.html) on http://127.0.0.1:{port}/", flush=True)
    server.serve_forever()
