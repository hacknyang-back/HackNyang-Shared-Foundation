import functools
import http.server
import threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Content-Security-Policy", "default-src 'self'")          # strictest useful policy: no inline script, no inline style
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


@pytest.fixture(scope="session")
def url():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture(scope="session")
def pw():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def chromium(pw):
    b = pw.chromium.launch()
    yield b
    b.close()


@pytest.fixture(params=["reduce"])
def motion(request):
    return request.param


@pytest.fixture
def page(chromium, motion):
    """A page that fails the test on any script error, console error (CSP included) or failed request."""
    ctx = chromium.new_context(viewport={"width": 1440, "height": 900}, color_scheme="light", reduced_motion=motion)
    p = ctx.new_page()
    p.problems = []
    watch(p)
    yield p
    ctx.close()
    assert p.problems == []


def watch(p):
    p.on("pageerror", lambda e: p.problems.append(f"script error: {e}"))
    p.on("console", lambda m: m.type == "error" and p.problems.append(f"console: {m.text}"))
    p.on("requestfailed", lambda r: p.problems.append(f"request failed: {r.url}"))


def stored(p, prefix, design=None, theme=None):
    js = "".join(f"localStorage.getItem('{prefix}.{k}') ?? localStorage.setItem('{prefix}.{k}', '{v}');" for k, v in (("design", design), ("theme", theme)) if v)
    p.add_init_script(f"if (location.protocol !== 'about:') {{ {js} }}")
