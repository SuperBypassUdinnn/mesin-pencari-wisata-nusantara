"""Spider for crawling AnekaTempatWisata.com destination articles.

AnekaTempatWisata is an Indonesian tourism portal with WordPress-based
destination write-ups covering beaches, waterfalls, mountains, museums, and
culinary tours across the archipelago. Replaces the previously configured
Wisato.id source, whose domain no longer resolves.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from bs4 import BeautifulSoup

from crawler.spiders.base_spider import BaseSpider

logger = logging.getLogger(__name__)


class AnekaTempatWisataSpider(BaseSpider):
    """Crawler spider for AnekaTempatWisata.com."""

    SOURCE_NAME = "anekatempatwisata"
    BASE_URL = "https://anekatempatwisata.com"
    URL_POOL_KEY = "anekatempatwisata"

    def __init__(self, rate_limit_delay: float = 0.4, timeout: int = 20) -> None:
        super().__init__(
            source_name=self.SOURCE_NAME,
            base_url=self.BASE_URL,
            rate_limit_delay=rate_limit_delay,
            timeout=timeout,
        )

    def parse_article(self, html: str, url: str) -> Optional[Dict[str, Any]]:
        """Parse an AnekaTempatWisata WordPress article page."""
        soup = BeautifulSoup(html, "html.parser")

        title_tag = soup.find("h1")
        if not title_tag:
            return None
        title = self.clean_text(title_tag.get_text())

        content_div = soup.select_one("div.entry-content")
        if not content_div:
            content_div = soup.select_one("article")
        if not content_div:
            return None

        for tag in content_div(["script", "style", "ins", "aside", "form"]):
            tag.decompose()

        content = self.clean_text(content_div.get_text(separator=" "))
        if len(content) < 300:
            return None

        return {
            "title": title,
            "content": content,
            "url": url,
            "source": self.SOURCE_NAME,
        }
