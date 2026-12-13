import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from secure_pipeline_demo.app import Handler, greet, health


def test_greet_defaults_to_world():
    assert greet(None) == "Hello, world!"
    assert greet("   ") == "Hello, world!"


def test_greet_escapes_html():
    assert greet("<script>alert(1)</script>") == "Hello, &lt;script&gt;alert(1)&lt;/script&gt;!"


def test_greet_truncates_long_names():
    assert len(greet("a" * 500)) == len("Hello, !") + 64


def test_health_payload():
    assert health()["status"] == "ok"


@pytest.fixture
def server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def test_http_health_and_security_headers(server):
    with urllib.request.urlopen(f"{server}/health") as resp:
        assert json.loads(resp.read())["status"] == "ok"
        assert resp.headers["X-Content-Type-Options"] == "nosniff"
        assert resp.headers["X-Frame-Options"] == "DENY"


def test_http_hello_is_escaped(server):
    with urllib.request.urlopen(f"{server}/hello?name=%3Cb%3E") as resp:
        assert resp.read().decode() == "Hello, &lt;b&gt;!"
