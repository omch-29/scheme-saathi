"""Run the whole app locally (no AWS needed): python3 local_server.py

Serves frontend/ and routes /api/* to the same Lambda handler. If boto3 / AWS
credentials are missing, results stay in English and stats stay at zero.
"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))


def load_env(path):
    """Tiny .env loader (KEY=VALUE per line). Existing environment variables win."""
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env(os.path.join(ROOT, ".env"))  # lets Amazon Translate work locally if keys are present
sys.path.insert(0, os.path.join(ROOT, "backend"))
import app  # noqa: E402

TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css"}


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _api(self, method):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode("utf-8") if length else ""
        event = {"requestContext": {"http": {"method": method}}, "rawPath": self.path.split("?")[0], "body": body}
        r = app.handler(event, None)
        self._send(r["statusCode"], r["body"].encode("utf-8"), r["headers"]["Content-Type"])

    def do_POST(self):
        self._api("POST")

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self._api("GET")
        name = "index.html" if self.path in ("/", "") else self.path.lstrip("/")
        path = os.path.normpath(os.path.join(ROOT, "frontend", name))
        if not path.startswith(os.path.join(ROOT, "frontend")) or not os.path.isfile(path):
            return self._send(404, b"Not found", "text/plain")
        with open(path, "rb") as f:
            self._send(200, f.read(), TYPES.get(os.path.splitext(path)[1], "application/octet-stream"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"Scheme Saathi running at http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
