"""Spider for crawling NativeIndonesia.com travel articles.

Specializes in nature, waterfall (curug), mountain trekking, and eco-tourism
reviews. Articles are fetched from the harvested URL pool and parsed from the
WordPress ``entry-content`` container.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from bs4 import BeautifulSoup

from crawler.spiders.base_spider import BaseSpider

logger = logging.getLogger(__name__)


class NativeIndonesiaSpider(BaseSpider):
    """Crawler spider for NativeIndonesia.com."""

    SOURCE_NAME = "nativeindonesia"
    BASE_URL = "https://nativeindonesia.com"
    URL_POOL_KEY = "nativeindonesia"

    def __init__(self, rate_limit_delay: float = 0.4, timeout: int = 20) -> None:
        super().__init__(
            source_name=self.SOURCE_NAME,
            base_url=self.BASE_URL,
            rate_limit_delay=rate_limit_delay,
            timeout=timeout,
        )

    def parse_article(self, html: str, url: str) -> Optional[Dict[str, Any]]:
        """Parse a NativeIndonesia WordPress article page."""
        soup = BeautifulSoup(html, "html.parser")

        title_tag = soup.find("h1", class_=lambda c: c and "entry-title" in c)
        if not title_tag:
            title_tag = soup.find("h1")
        if not title_tag:
            return None

        title = self.clean_text(title_tag.get_text())

        content_div = soup.find("div", class_=lambda c: c and "entry-content" in c)
        if not content_div:
            content_div = soup.find("article")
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
