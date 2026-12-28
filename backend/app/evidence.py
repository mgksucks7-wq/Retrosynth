"""Optional live evidence lookup via a documented search API (Brave Search API).

Guarantees:
  * No request is made in local-only mode or when external search is disabled.
  * The exact outbound request is built first (preview_request) so the UI can show what
    leaves the machine and ask for confirmation. send() refuses without confirmed=True.
  * Results are cached and rate limited. Snippets are stored as leads, never as final evidence.
  * 'official' is decided from a maintained domain allowlist, not from how a result looks.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import threading
import time
from dataclasses import dataclass, asdict
from urllib.parse import urlparse

import httpx
from sqlalchemy import select

from .config import Settings
from .db import Database, EvidenceItem, Setting, utcnow

BRAVE_URL = "https://api.search.brave.com/res/v1/web/search"

# Exact host or parent-domain matches only. Review before relying on it.
OFFICIAL_DOMAINS = {
    "deadiversion.usdoj.gov", "ecfr.gov", "www.ecfr.gov", "federalregister.gov",
    "www.federalregister.gov", "epa.gov", "comptox.epa.gov", "pubchem.ncbi.nlm.nih.gov",
    "ncbi.nlm.nih.gov", "monographs.iarc.who.int", "iarc.who.int", "echa.europa.eu",
    "osha.gov", "www.osha.gov", "cdc.gov", "niosh.cdc.gov", "nih.gov",
}


class EvidenceError(Exception):
    pass


class ExternalSearchBlocked(EvidenceError):
    pass


def domain_of(url: str) -> str:
    return (urlparse(url).hostname or "").lower()


def is_official(url: str) -> bool:
    d = domain_of(url)
    if not d:
        return False
    return any(d == o or d.endswith("." + o) for o in OFFICIAL_DOMAINS)


@dataclass
class OutboundPreview:
    provider: str
    url: str
    query: str
    sends: str  # human-readable statement of exactly what leaves the machine


class EvidenceClient:
    def __init__(self, settings: Settings, db: Database, api_key: str | None,
                 transport: httpx.BaseTransport | None = None):
        self.settings = settings
        self.db = db
        self.api_key = api_key
        self._transport = transport
        self._last = 0.0
        self._lock = threading.Lock()

    def preview_request(self, query: str) -> OutboundPreview:
        q = query.strip()
        if not q:
            raise EvidenceError("Empty query")
        return OutboundPreview(
            provider=self.settings.search_provider, url=BRAVE_URL, query=q,
            sends=f"HTTPS GET to {BRAVE_URL} with query text {q!r} and your API key header. "
                  "No project files, structures or other records are sent.")

    def _guard(self) -> None:
        if self.settings.local_only:
            raise ExternalSearchBlocked("Local-only mode is on; no external requests are made.")
        if not self.settings.external_search_enabled:
            raise ExternalSearchBlocked("External search is disabled in settings.")
        if not self.api_key:
            raise EvidenceError("No search API key configured.")

    def _cache_key(self, query: str) -> str:
        return hashlib.sha256(f"{self.settings.search_provider}|{query.strip().lower()}".encode()).hexdigest()

    def cached(self, query: str) -> list[dict] | None:
        key = "evcache:" + self._cache_key(query)
        with self.db.session() as s:
            row = s.get(Setting, key)
            if not row:
                return None
            data = json.loads(row.value)
        age = time.time() - data["at"]
        if age > self.settings.search_cache_ttl_s:
            return None
        return data["items"]

    def search(self, query: str, *, confirmed: bool, refresh: bool = False, count: int = 5) -> dict:
        """Run a search. Returns {'items': [...], 'from_cache': bool, 'stale': bool}."""
        preview = self.preview_request(query)
        if not refresh:
            hit = self.cached(query)
            if hit is not None:  # cache hits need no network, so no guard
                return {"items": hit, "from_cache": True, "stale": False, "preview": asdict(preview)}
        self._guard()
        if not confirmed:
            raise ExternalSearchBlocked("Confirmation required before sending: " + preview.sends)
        with self._lock:
            wait = self.settings.search_min_interval_s - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
        try:
            with httpx.Client(timeout=self.settings.http_timeout_s, transport=self._transport) as c:
                r = c.get(BRAVE_URL, params={"q": preview.query, "count": count},
                          headers={"X-Subscription-Token": self.api_key, "Accept": "application/json"})
        except httpx.TimeoutException as exc:
            raise EvidenceError("Search timed out") from exc
        except httpx.HTTPError as exc:
            raise EvidenceError(f"Network error: {type(exc).__name__}") from exc
        if r.status_code == 429:
            raise EvidenceError("Rate limited by provider (HTTP 429); try again later")
        if r.status_code in (401, 403):
            raise EvidenceError("Provider rejected the API key")
        if r.status_code >= 400:
            raise EvidenceError(f"Provider error HTTP {r.status_code}")
        try:
            results = r.json().get("web", {}).get("results", [])
        except ValueError as exc:
            raise EvidenceError("Provider returned invalid JSON") from exc
        now = utcnow()
        items = []
        with self.db.session() as s:
            for res in results:
                url = res.get("url") or ""
                if not url.startswith(("http://", "https://")):
                    continue
                item = dict(query=preview.query, provider=self.settings.search_provider,
                            title=res.get("title") or "", url=url,
                            snippet=res.get("description") or "", domain=domain_of(url),
                            official=is_official(url), retrieved_at=now.isoformat())
                s.add(EvidenceItem(query=item["query"], provider=item["provider"], title=item["title"],
                                   url=url, snippet=item["snippet"], domain=item["domain"],
                                   official=item["official"], retrieved_at=now))
                items.append(item)
            s.merge(Setting(key="evcache:" + self._cache_key(query),
                            value=json.dumps({"at": time.time(), "items": items})))
        return {"items": items, "from_cache": False, "stale": False, "preview": asdict(preview),
                "note": "Search snippets are leads, not final evidence. Confirm on the source page."}


def is_stale(retrieved_at_iso: str, stale_after_days: int) -> bool:
    t = dt.datetime.fromisoformat(retrieved_at_iso)
    return (utcnow() - t).days > stale_after_days
