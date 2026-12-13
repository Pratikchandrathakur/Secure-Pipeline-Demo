"""A minimal, dependency-free HTTP service.

It exists so the pipeline has real code to test, scan, build and sign.
"""

from __future__ import annotations

import html
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import __version__

MAX_NAME_LENGTH = 64


def greet(name: str | None) -> str:
    """Return an HTML-escaped greeting, trimmed to a safe length."""
    cleaned = (name or "world").strip()[:MAX_NAME_LENGTH] or "world"
    return f"Hello, {html.escape(cleaned)}!"


def health() -> dict[str, str]:
    """Health payload for load balancers and smoke tests."""
    return {"status": "ok", "version": __version__}


class Handler(BaseHTTPRequestHandler):
    server_version = "secure-pipeline-demo"
    sys_version = ""

    def _send(self, status: int, body: str, content_type: str) -> None:
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802 (http.server naming)
        url = urlparse(self.path)
        if url.path == "/health":
            self._send(200, json.dumps(health()), "application/json")
        elif url.path == "/hello":
            name = parse_qs(url.query).get("name", [None])[0]
            self._send(200, greet(name), "text/html")
        else:
            self._send(404, json.dumps({"error": "not found"}), "application/json")

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return  # keep container logs quiet in the demo


def main() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main()
