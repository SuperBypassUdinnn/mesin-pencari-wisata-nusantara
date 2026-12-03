"""Crawler package for the Indonesian tourism vertical search engine."""

from crawler.spiders import (
    SPIDER_CLASSES,
    AnekaTempatWisataSpider,
    IndonesiaTravelSpider,
    NativeIndonesiaSpider,
)
from crawler.spiders.base_spider import BaseSpider

__all__ = [
    "SPIDER_CLASSES",
    "AnekaTempatWisataSpider",
    "BaseSpider",
    "IndonesiaTravelSpider",
    "NativeIndonesiaSpider",
]
