"""Crawler spiders for the Indonesian tourism vertical search engine.

Three live sources are supported:

- ``nativeindonesia``: NativeIndonesia.com travel articles.
- ``indonesiatravel``: Indonesia.travel destination and travel-idea pages.
- ``anekatempatwisata``: AnekaTempatWisata.com destination articles.
"""

from crawler.spiders.anekatempatwisata import AnekaTempatWisataSpider
from crawler.spiders.indonesiatravel import IndonesiaTravelSpider
from crawler.spiders.nativeindonesia import NativeIndonesiaSpider

SPIDER_CLASSES = (
    NativeIndonesiaSpider,
    IndonesiaTravelSpider,
    AnekaTempatWisataSpider,
)

__all__ = [
    "SPIDER_CLASSES",
    "AnekaTempatWisataSpider",
    "IndonesiaTravelSpider",
    "NativeIndonesiaSpider",
]
