"""Polite HTTP fetching for public documents.

Rules from the project brief, enforced here so every scraper gets them:
- Respect robots.txt.
- At most one request every MIN_INTERVAL_SECONDS per host, or the site's Crawl-delay if longer.
- A descriptive User-Agent.
- Cache every file; re-fetch with ETag / Last-Modified so unchanged files are not downloaded again.
- Public documents only: if a site answers with a bot challenge (e.g. Cloudflare
  "Just a moment..."), stop and report it. Never try to get around it.
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import time
import urllib.robotparser
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import requests

MIN_INTERVAL_SECONDS = 2.5
TIMEOUT_SECONDS = 60
# Set SCRAPER_CONTACT (an email or URL) so site owners can reach you about the bot.
USER_AGENT = "PinuiTracker/0.1 (urban-renewal document tracker; public documents only{contact})".format(
    contact=f"; contact: {os.environ['SCRAPER_CONTACT']}" if os.environ.get("SCRAPER_CONTACT") else ""
)


class BlockedByBotProtection(Exception):
    """The site served a bot challenge instead of the document."""


class DisallowedByRobots(Exception):
    """robots.txt does not allow this URL for our User-Agent."""


@dataclass
class CachedFile:
    url: str
    path: str  # local file
    sha256: str
    content_type: str | None
    etag: str | None
    last_modified: str | None
    fetched_at: str  # ISO time of the last successful check
    from_cache: bool  # True if the server said "not modified"


def _is_bot_challenge(resp: requests.Response) -> bool:
    if resp.headers.get("cf-mitigated") == "challenge":
        return True
    if resp.status_code in (403, 429, 503) and "text/html" in resp.headers.get("content-type", ""):
        head = resp.text[:2000].lower()
        return "just a moment" in head or "attention required" in head or "captcha" in head
    return False


class PoliteFetcher:
    def __init__(self, cache_dir: str | Path, user_agent: str = USER_AGENT, min_interval: float = MIN_INTERVAL_SECONDS):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.min_interval = min_interval
        self.session = requests.Session()
        self.session.headers["User-Agent"] = user_agent
        self.user_agent = user_agent
        self._last_request: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}
        self._crawl_delay: dict[str, float] = {}  # host -> Crawl-delay from robots.txt, when longer than ours
        self._blocked_hosts: set[str] = set()  # hosts that served a bot challenge: no more requests this run

    # -- helpers -------------------------------------------------------------
    def _wait_turn(self, host: str) -> None:
        last = self._last_request.get(host)
        if last is not None:
            interval = max(self.min_interval, self._crawl_delay.get(host, 0))
            delay = interval - (time.monotonic() - last)
            if delay > 0:
                time.sleep(delay)
        self._last_request[host] = time.monotonic()

    def _get(self, url: str, headers: dict | None = None) -> requests.Response:
        host = urlsplit(url).netloc
        if host in self._blocked_hosts:
            raise BlockedByBotProtection(f"{host} served a bot challenge earlier in this run; not retrying.")
        self._wait_turn(host)
        resp = self.session.get(url, headers=headers or {}, timeout=TIMEOUT_SECONDS)
        if _is_bot_challenge(resp):
            self._blocked_hosts.add(host)
            raise BlockedByBotProtection(
                f"{host} answered with a bot challenge (HTTP {resp.status_code}). "
                "Not bypassing it: download the file by hand or ask the site for access."
            )
        return resp

    def _robots_for(self, url: str) -> urllib.robotparser.RobotFileParser:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._robots:
            rp = urllib.robotparser.RobotFileParser(origin + "/robots.txt")
            resp = self._get(origin + "/robots.txt")
            if resp.status_code in (401, 403):
                rp.disallow_all = True  # same choice as Python's robotparser: be conservative
            elif resp.status_code >= 400:
                rp.allow_all = True  # no robots.txt: everything allowed (RFC 9309)
            else:
                rp.parse(resp.text.splitlines())
                delay = rp.crawl_delay(self.user_agent)
                if delay:
                    self._crawl_delay[parts.netloc] = float(delay)
            self._robots[origin] = rp
        return self._robots[origin]

    def _meta_path(self, url: str) -> Path:
        return self.cache_dir / "meta" / (hashlib.sha1(url.encode()).hexdigest() + ".json")

    # -- public API ----------------------------------------------------------
    def fetch(self, url: str) -> CachedFile:
        if not self._robots_for(url).can_fetch(self.user_agent, url):
            raise DisallowedByRobots(url)

        meta_path = self._meta_path(url)
        cached = json.loads(meta_path.read_text()) if meta_path.exists() else None
        headers = {}
        if cached and Path(cached["path"]).exists():
            if cached.get("etag"):
                headers["If-None-Match"] = cached["etag"]
            if cached.get("last_modified"):
                headers["If-Modified-Since"] = cached["last_modified"]

        resp = self._get(url, headers)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if resp.status_code == 304 and cached:
            cached.update(fetched_at=now, from_cache=True)
            meta_path.write_text(json.dumps(cached, ensure_ascii=False, indent=2))
            return CachedFile(**cached)
        resp.raise_for_status()

        body = resp.content
        sha = hashlib.sha256(body).hexdigest()
        content_type = resp.headers.get("content-type", "").split(";")[0] or None
        suffix = Path(urlsplit(url).path).suffix or mimetypes.guess_extension(content_type or "") or ".bin"
        file_path = self.cache_dir / "files" / f"{sha}{suffix}"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        if not file_path.exists():  # same content already stored: keep one copy
            file_path.write_bytes(body)

        result = CachedFile(
            url=url,
            path=str(file_path),
            sha256=sha,
            content_type=content_type,
            etag=resp.headers.get("etag"),
            last_modified=resp.headers.get("last-modified"),
            fetched_at=now,
            from_cache=bool(cached and cached.get("sha256") == sha),
        )
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        meta_path.write_text(json.dumps(asdict(result), ensure_ascii=False, indent=2))
        return result
