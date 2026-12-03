"""Base spider implementation for Indonesian tourism portals.

Provides polite rate limiting, a standardized user agent, retry handling,
HTML cleaning utilities, URL-pool loading, and a consistent document schema.

Every concrete spider performs real HTTP requests: :meth:`crawl` reads the
harvested URL pool for its source, fetches each article, and parses the HTML
with the source-specific :meth:`parse_article` implementation.
"""

from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from bs4 import BeautifulSoup

from crawler.classify import infer_category, infer_location

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
URL_POOL_FILE = REPO_ROOT / "crawler" / "url_pools.json"

_POOL_CACHE: Optional[Dict[str, List[str]]] = None


def load_url_pools(path: Optional[Path] = None) -> Dict[str, List[str]]:
    """Load the harvested URL pools from ``crawler/url_pools.json``.

    Keys starting with ``_`` hold provenance metadata and are skipped.
    """
    global _POOL_CACHE
    if _POOL_CACHE is not None and path is None:
        return _POOL_CACHE

    pool_path = path or URL_POOL_FILE
    with open(pool_path, "r", encoding="utf-8") as handle:
        raw = json.load(handle)
    pools = {
        key: value
        for key, value in raw.items()
        if not key.startswith("_") and isinstance(value, list)
    }
    if path is None:
        _POOL_CACHE = pools
    return pools


class BaseSpider:
    """Abstract base crawler spider for Indonesian tourism web scraping."""

    USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "WisataNusantaraBot/1.0 (Kelompok 10 Educational IR Project)"
    )

    #: Key used to look up this source's URL pool.
    URL_POOL_KEY = ""

    def __init__(
        self,
        source_name: str,
        base_url: str,
        rate_limit_delay: float = 0.4,
        timeout: int = 20,
        retries: int = 2,
    ) -> None:
        self.source_name = source_name
        self.base_url = base_url
        self.rate_limit_delay = rate_limit_delay
        self.timeout = timeout
        self.retries = retries
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": self.USER_AGENT,
                "Accept-Language": "id,en;q=0.9",
                "Accept": (
                    "text/html,application/xhtml+xml,"
                    "application/xml;q=0.9,*/*;q=0.8"
                ),
            }
        )

    # -- HTTP ---------------------------------------------------------------

    def fetch(self, url: str) -> Optional[str]:
        """Fetch raw HTML with polite rate limiting and bounded retries."""
        last_status: Optional[int] = None
        for attempt in range(self.retries + 1):
            time.sleep(self.rate_limit_delay)
            try:
                response = self.session.get(url, timeout=self.timeout)
            except requests.RequestException as exc:
                logger.warning(
                    "Fetch attempt %d/%d failed for %s: %s",
                    attempt + 1,
                    self.retries + 1,
                    url,
                    exc,
                )
                continue
            if response.status_code == 200:
                return response.text
            last_status = response.status_code
            # Retry only transient server-side failures.
            if response.status_code < 500:
                break
        logger.warning("Skipping %s (HTTP %s)", url, last_status)
        return None

    # -- Text utilities -----------------------------------------------------

    @staticmethod
    def clean_text(raw_text: str) -> str:
        """Strip excess whitespace and unwanted characters."""
        if not raw_text:
            return ""
        text = re.sub(r"\s+", " ", raw_text)
        text = re.sub(r"\s+([.,!?;:])", r"\1", text)
        return text.strip()

    @staticmethod
    def strip_html(html_content: str) -> str:
        """Strip HTML tags while preserving text boundaries."""
        soup = BeautifulSoup(html_content, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        return BaseSpider.clean_text(soup.get_text(separator=" "))

    # -- Document assembly --------------------------------------------------

    def build_document(
        self,
        doc_id: str,
        title: str,
        content: str,
        url: str,
        location: str = "",
        category: str = "",
    ) -> Dict[str, Any]:
        """Format a document into the standardized corpus schema.

        When ``location`` or ``category`` is empty they are inferred from the
        URL, title, and body instead of being hard-coded per source.
        """
        clean_title = self.clean_text(title)
        clean_content = self.clean_text(content)
        return {
            "doc_id": doc_id,
            "title": clean_title,
            "content": clean_content,
            "url": url.strip(),
            "source": self.source_name,
            "location": self.clean_text(location)
            or infer_location(url=url, title=clean_title, content=clean_content),
            "category": self.clean_text(category)
            or infer_category(title=clean_title, content=clean_content),
        }

    # -- Crawling -----------------------------------------------------------

    def parse_article(self, html: str, url: str) -> Optional[Dict[str, Any]]:
        """Parse a single article page. Implemented by each concrete spider."""
        raise NotImplementedError("Subclasses must implement parse_article().")

    def crawl_urls(
        self,
        urls: List[str],
        limit: Optional[int] = None,
        doc_id_prefix: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Fetch and parse each URL, returning standard corpus documents.

        Failures are logged and skipped; one broken page never aborts the run.
        """
        selected = urls[:limit] if limit is not None else urls
        prefix = doc_id_prefix or self.source_name
        documents: List[Dict[str, Any]] = []

        for index, url in enumerate(selected, start=1):
            html = self.fetch(url)
            if html is None:
                continue
            parsed = self.parse_article(html, url)
            if parsed is None:
                logger.warning("Parser rejected %s", url)
                continue
            doc_id = f"{prefix}_{len(documents) + 1:04d}"
            documents.append(
                self.build_document(
                    doc_id=doc_id,
                    title=parsed.get("title", ""),
                    content=parsed.get("content", ""),
                    url=parsed.get("url", url),
                    location=parsed.get("location", ""),
                    category=parsed.get("category", ""),
                )
            )
            logger.info(
                "[%s] %d/%d parsed %s", self.source_name, index, len(selected), url
            )

        return documents

    def crawl(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Fetch this source's URL pool and parse each article."""
        pools = load_url_pools()
        urls = pools.get(self.URL_POOL_KEY, [])
        if not urls:
            logger.warning("No URL pool configured for source %s", self.source_name)
            return []
        return self.crawl_urls(urls, limit=limit, doc_id_prefix=self.source_name)
