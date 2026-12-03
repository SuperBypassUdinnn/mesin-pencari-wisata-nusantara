"""Spider for crawling Indonesia.travel official tourism articles.

Covers destination guides and travel-idea articles published by the Indonesian
Ministry of Tourism. The article body lives in the ``dtl-article`` container,
which is shared by both page types.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from bs4 import BeautifulSoup

from crawler.spiders.base_spider import BaseSpider

logger = logging.getLogger(__name__)


class IndonesiaTravelSpider(BaseSpider):
    """Crawler spider for the Indonesia.travel portal."""

    SOURCE_NAME = "indonesiatravel"
    BASE_URL = "https://www.indonesia.travel"
    URL_POOL_KEY = "indonesiatravel"

    def __init__(self, rate_limit_delay: float = 0.4, timeout: int = 20) -> None:
        super().__init__(
            source_name=self.SOURCE_NAME,
            base_url=self.BASE_URL,
            rate_limit_delay=rate_limit_delay,
            timeout=timeout,
        )

    def parse_article(self, html: str, url: str) -> Optional[Dict[str, Any]]:
        """Parse an Indonesia.travel destination or travel-idea page."""
        soup = BeautifulSoup(html, "html.parser")

        title_tag = soup.find("h1")
        if not title_tag:
            return None
        title = self.clean_text(title_tag.get_text())

        content_div = soup.select_one("div.dtl-article")
        if not content_div:
            content_div = soup.select_one("main")
        if not content_div:
            return None

        for tag in content_div(["script", "style", "nav", "footer", "form", "aside"]):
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
