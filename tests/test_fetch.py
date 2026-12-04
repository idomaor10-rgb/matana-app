"""The scraping rules, checked against a tiny local web server."""

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from pipeline.common.fetch import BlockedByBotProtection, DisallowedByRobots, PoliteFetcher

ROBOTS = b"User-agent: *\nDisallow: /private/\nCrawl-delay: 1\n"
PDF = b"%PDF-1.4 fake protocol"


class Handler(BaseHTTPRequestHandler):
    hits: list[str] = []

    def log_message(self, *args):  # keep test output quiet
        pass

    def do_GET(self):
        Handler.hits.append(self.path)
        if self.path == "/robots.txt":
            self._send(200, ROBOTS, "text/plain")
        elif self.path == "/uploads/n/1.pdf":
            if self.headers.get("If-None-Match") == '"v1"':
                self.send_response(304)
                self.end_headers()
            else:
                self._send(200, PDF, "application/pdf", {"ETag": '"v1"'})
        elif self.path == "/challenge.pdf":
            self._send(403, b"<title>Just a moment...</title>", "text/html", {"cf-mitigated": "challenge"})
        else:
            self._send(404, b"not found", "text/plain")

    def _send(self, code, body, ctype, headers=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    monkeypatch.setenv("no_proxy", "127.0.0.1,localhost")
    Handler.hits = []
    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


def test_downloads_then_uses_etag_cache(server, tmp_path):
    f = PoliteFetcher(tmp_path, min_interval=0)
    first = f.fetch(server + "/uploads/n/1.pdf")
    assert open(first.path, "rb").read() == PDF and not first.from_cache
    second = f.fetch(server + "/uploads/n/1.pdf")
    assert second.from_cache and second.sha256 == first.sha256


def test_respects_robots(server, tmp_path):
    f = PoliteFetcher(tmp_path, min_interval=0)
    with pytest.raises(DisallowedByRobots):
        f.fetch(server + "/private/doc.pdf")
    assert "/private/doc.pdf" not in Handler.hits


def test_stops_at_bot_challenge(server, tmp_path):
    f = PoliteFetcher(tmp_path, min_interval=0)
    with pytest.raises(BlockedByBotProtection):
        f.fetch(server + "/challenge.pdf")
    hits_before = len(Handler.hits)
    with pytest.raises(BlockedByBotProtection):
        f.fetch(server + "/uploads/n/1.pdf")  # same host: no further requests this run
    assert len(Handler.hits) == hits_before


def test_rate_limit_spaces_requests(server, tmp_path):
    import time

    f = PoliteFetcher(tmp_path, min_interval=0.3)
    start = time.monotonic()
    f.fetch(server + "/uploads/n/1.pdf")  # robots.txt + file = 2 requests
    f.fetch(server + "/uploads/n/1.pdf")  # 1 more request
    assert time.monotonic() - start >= 0.6


def test_honors_crawl_delay_from_robots(server, tmp_path):
    import time

    f = PoliteFetcher(tmp_path, min_interval=0)  # robots.txt asks for 1 s (whole seconds only)
    start = time.monotonic()
    f.fetch(server + "/uploads/n/1.pdf")  # robots.txt + file
    f.fetch(server + "/uploads/n/1.pdf")
    assert time.monotonic() - start >= 2.0
