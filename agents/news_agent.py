"""
Agent 3 — News Agent
Fetches financial headlines from RSS feeds.
Caches results for NEWS_CACHE_TTL seconds.
"""
import time
import logging
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Optional

import requests

from config import NEWS_FEEDS, MAX_NEWS_ITEMS, NEWS_CACHE_TTL
from models import NewsItem

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Bloomberg Terminal v1.0; finance dashboard)",
}


class NewsAgent:
    """
    Agent 3 — News
    Responsibilities: parse RSS feeds, deduplicate headlines, return NewsItem list.
    """

    def __init__(self):
        self._cache: list[NewsItem] = []
        self._cache_ts: float = 0.0

    # ── Tool: fetch_news ───────────────────────────────────────────────────
    def fetch(self, force: bool = False) -> list[NewsItem]:
        """
        Main tool exposed to the Orchestrator.
        Returns cached news if fresh, otherwise fetches live RSS.
        """
        now = time.time()
        if not force and self._cache and (now - self._cache_ts) < NEWS_CACHE_TTL:
            return self._cache

        items = self._fetch_all_feeds()
        self._cache = items
        self._cache_ts = now
        return items

    # ── Internal ───────────────────────────────────────────────────────────
    def _fetch_all_feeds(self) -> list[NewsItem]:
        seen_headlines: set[str] = set()
        results: list[NewsItem] = []

        for feed_url in NEWS_FEEDS:
            if len(results) >= MAX_NEWS_ITEMS:
                break
            try:
                resp = requests.get(feed_url, headers=HEADERS, timeout=8)
                resp.raise_for_status()
                items = self._parse_rss(resp.text, feed_url)
                for item in items:
                    key = item.headline.lower()[:60]
                    if key not in seen_headlines:
                        seen_headlines.add(key)
                        results.append(item)
                    if len(results) >= MAX_NEWS_ITEMS:
                        break
            except Exception as exc:
                log.warning("Feed %s failed: %s", feed_url, exc)

        # Fallback placeholder news if all feeds fail
        if not results:
            results = self._placeholder_news()

        return results[:MAX_NEWS_ITEMS]

    def _parse_rss(self, xml_text: str, source_url: str) -> list[NewsItem]:
        items: list[NewsItem] = []
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as exc:
            log.warning("XML parse error: %s", exc)
            return items

        source_name = self._source_name(source_url)
        # Handle both RSS 2.0 and Atom-style feeds
        channel = root.find("channel")
        entries = (channel or root).findall("item")
        if not entries:
            entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")

        for entry in entries:
            title = (
                self._text(entry, "title") or
                self._text(entry, "{http://www.w3.org/2005/Atom}title") or ""
            ).strip()
            url = (
                self._text(entry, "link") or
                self._text(entry, "{http://www.w3.org/2005/Atom}link") or ""
            ).strip()
            pub_raw = (
                self._text(entry, "pubDate") or
                self._text(entry, "{http://www.w3.org/2005/Atom}published") or ""
            )
            published: Optional[datetime] = None
            try:
                published = parsedate_to_datetime(pub_raw)
            except Exception:
                pass

            if title:
                items.append(NewsItem(
                    headline=title,
                    source=source_name,
                    url=url,
                    published=published,
                ))
        return items

    @staticmethod
    def _text(element, tag: str) -> Optional[str]:
        child = element.find(tag)
        return child.text if child is not None else None

    @staticmethod
    def _source_name(url: str) -> str:
        if "yahoo" in url:      return "Yahoo Finance"
        if "reuters" in url:    return "Reuters"
        if "google" in url:     return "Google News"
        if "cnbc" in url:       return "CNBC"
        if "bloomberg" in url:  return "Bloomberg"
        return "Financial News"

    @staticmethod
    def _placeholder_news() -> list[NewsItem]:
        """Shown when all RSS feeds are unavailable."""
        return [
            NewsItem(
                headline="Markets open mixed as investors await economic data",
                source="Market Wire",
                url="",
                layman_summary="Stocks started the day without a clear direction — some went up, some down — as investors wait for new economic reports before making big decisions.",
            ),
            NewsItem(
                headline="Federal Reserve officials signal patience on rate cuts",
                source="Market Wire",
                url="",
                layman_summary="The central bank (which controls borrowing costs) says it's in no rush to lower interest rates — meaning loans and mortgages may stay more expensive for longer.",
            ),
            NewsItem(
                headline="Tech sector leads gains amid strong earnings season",
                source="Market Wire",
                url="",
                layman_summary="Technology companies (apps, software, chips) are rising the most today because many just reported better profits than Wall Street expected.",
            ),
        ]
