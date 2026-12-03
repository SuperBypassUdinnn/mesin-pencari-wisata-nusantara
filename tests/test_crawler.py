"""Unit tests for the live crawler, URL pools, and metadata inference.

These tests never touch the network. HTML parsing is exercised against inline
fixtures, and corpus assertions read the committed data files.
"""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pytest

from crawler.classify import (
    CATEGORY_ALAM,
    CATEGORY_BAHARI,
    CATEGORY_BUDAYA,
    CATEGORY_KULINER,
    CATEGORY_UMUM,
    infer_category,
    infer_location,
)
from crawler.spiders.anekatempatwisata import AnekaTempatWisataSpider
from crawler.spiders.base_spider import BaseSpider, load_url_pools
from crawler.spiders.indonesiatravel import IndonesiaTravelSpider
from crawler.spiders.nativeindonesia import NativeIndonesiaSpider

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_JSON = REPO_ROOT / "data" / "raw" / "corpus_raw.json"
RAW_CSV = REPO_ROOT / "data" / "raw" / "corpus_raw.csv"

LONG_BODY = (
    "Kawasan wisata ini menyajikan panorama alam yang asri dengan udara sejuk "
    "dan jalur setapak yang tertata rapi. Pengunjung dapat menikmati berbagai "
    "spot foto, area bersantai, serta fasilitas umum yang memadai untuk keluarga. "
    "Pengelola merawat kebersihan lokasi dan menyediakan papan informasi arah. "
    "Tiket masuk terjangkau dan area parkir luas tersedia di dekat gerbang utama."
)


def _html(title: str, container_class: str, body: str = LONG_BODY) -> str:
    return (
        "<html><body>"
        f"<h1 class='entry-title'>{title}</h1>"
        f"<div class='{container_class}'><p>{body}</p></div>"
        "</body></html>"
    )


# ---------------------------------------------------------------------------
# URL pool integrity
# ---------------------------------------------------------------------------


def test_url_pools_cover_three_live_sources():
    pools = load_url_pools()
    assert set(pools) == {"nativeindonesia", "indonesiatravel", "anekatempatwisata"}


def test_url_pools_have_enough_entries():
    pools = load_url_pools()
    total = sum(len(urls) for urls in pools.values())
    assert total >= 600, f"Expected at least 600 harvested URLs, found {total}"
    for source, urls in pools.items():
        assert len(urls) >= 150, f"{source} has only {len(urls)} URLs"


def test_url_pools_are_unique_https_and_domain_bound():
    pools = load_url_pools()
    expected_domains = {
        "nativeindonesia": "nativeindonesia.com",
        "indonesiatravel": "indonesia.travel",
        "anekatempatwisata": "anekatempatwisata.com",
    }
    for source, urls in pools.items():
        assert len(urls) == len(set(urls)), f"Duplicate URLs in {source}"
        for url in urls:
            assert url.startswith("https://"), url
            assert expected_domains[source] in url, url


def test_url_pool_metadata_records_provenance():
    with open(
        REPO_ROOT / "crawler" / "url_pools.json", "r", encoding="utf-8"
    ) as handle:
        document = json.load(handle)
    meta = document["_meta"]
    assert meta["harvested_at_utc"]
    assert set(meta["sources"]) == {
        "nativeindonesia",
        "indonesiatravel",
        "anekatempatwisata",
    }


# ---------------------------------------------------------------------------
# HTML parsing
# ---------------------------------------------------------------------------


def test_nativeindonesia_parser_extracts_article():
    spider = NativeIndonesiaSpider()
    parsed = spider.parse_article(
        _html("Curug Leuwi Hejo", "entry-content"),
        "https://nativeindonesia.com/curug-leuwi-hejo/",
    )
    assert parsed is not None
    assert parsed["title"] == "Curug Leuwi Hejo"
    assert len(parsed["content"]) >= 300


def test_indonesiatravel_parser_extracts_dtl_article():
    spider = IndonesiaTravelSpider()
    parsed = spider.parse_article(
        _html("Pantai Widodaren", "dtl-article"),
        "https://www.indonesia.travel/id/id/destination/java/yogyakarta/pantai-widodaren/",
    )
    assert parsed is not None
    assert parsed["title"] == "Pantai Widodaren"
    assert len(parsed["content"]) >= 300


def test_anekatempatwisata_parser_extracts_entry_content():
    spider = AnekaTempatWisataSpider()
    parsed = spider.parse_article(
        _html("Wisata Bandung", "entry-content"),
        "https://anekatempatwisata.com/wisata-bandung-cihampelas-walk/",
    )
    assert parsed is not None
    assert parsed["title"] == "Wisata Bandung"
    assert len(parsed["content"]) >= 300


@pytest.mark.parametrize(
    "spider, container",
    [
        (NativeIndonesiaSpider(), "entry-content"),
        (IndonesiaTravelSpider(), "dtl-article"),
        (AnekaTempatWisataSpider(), "entry-content"),
    ],
)
def test_parsers_reject_short_or_empty_pages(spider, container):
    empty = "<html><body></body></html>"
    assert spider.parse_article(empty, "https://example.com") is None
    short = _html("Judul", container, body="Terlalu pendek.")
    assert spider.parse_article(short, "https://example.com") is None


# ---------------------------------------------------------------------------
# Metadata inference
# ---------------------------------------------------------------------------


def test_location_from_indonesia_travel_url():
    location = infer_location(
        url="https://www.indonesia.travel/id/id/destination/java/yogyakarta/pantai-widodaren/"
    )
    assert location == "D.I. Yogyakarta"


def test_location_from_indonesia_travel_region_slug():
    location = infer_location(
        url="https://www.indonesia.travel/id/id/destination/java/east-java/air-terjun-tumpak-sewu/"
    )
    assert location == "Jawa Timur"


def test_location_from_title_keywords():
    assert infer_location(title="Pesona Danau Toba Sumatera Utara") == "Sumatera Utara"
    assert infer_location(title="Menikmati Sunset di Kuta Bali") == "Bali"


def test_location_keywords_match_case_insensitively():
    """Regression: province keywords are title-case in the table, text is not."""
    assert infer_location(title="Wisata Bali - Tanah Lot") == "Bali"
    assert infer_location(title="Liburan Murah ke jawa barat") == "Jawa Barat"


def test_location_falls_back_to_indonesia():
    assert infer_location(title="Panduan Liburan Hemat") == "Indonesia"


def test_category_inference_rules():
    assert infer_category(title="Pesona Pantai Pasir Putih") == CATEGORY_BAHARI
    assert infer_category(title="Keindahan Curug Leuwi Hejo") == CATEGORY_ALAM
    assert infer_category(title="Sejarah Candi Borobudur") == CATEGORY_BUDAYA
    assert infer_category(title="Wisata Kuliner Bandung") == CATEGORY_KULINER
    assert infer_category(title="Panduan Umum Perjalanan") == CATEGORY_UMUM


def test_build_document_infers_missing_metadata():
    spider = NativeIndonesiaSpider()
    document = spider.build_document(
        doc_id="nativeindonesia_0001",
        title="Pesona Pantai Kuta Bali",
        content=LONG_BODY,
        url="https://nativeindonesia.com/pantai-kuta-bali/",
    )
    assert document["source"] == "nativeindonesia"
    assert document["location"] == "Bali"
    assert document["category"] == CATEGORY_BAHARI


# ---------------------------------------------------------------------------
# Crawled corpus
# ---------------------------------------------------------------------------


def test_raw_corpus_files_exist():
    assert RAW_JSON.exists(), f"Raw corpus JSON missing at {RAW_JSON}"
    assert RAW_CSV.exists(), f"Raw corpus CSV missing at {RAW_CSV}"


def test_raw_corpus_volume_and_schema():
    with open(RAW_JSON, "r", encoding="utf-8") as handle:
        documents = json.load(handle)

    assert len(documents) >= 600, (
        f"Expected >= 600 raw documents, found {len(documents)}"
    )
    required_keys = {
        "doc_id",
        "title",
        "content",
        "url",
        "source",
        "location",
        "category",
    }
    for document in documents:
        assert required_keys.issubset(document), document.get("doc_id")
        assert len(document["title"].strip()) > 5
        assert len(document["content"].strip()) >= 300
        assert document["source"] in {
            "nativeindonesia",
            "indonesiatravel",
            "anekatempatwisata",
        }
        assert document["url"].startswith("https://")


def test_raw_corpus_ids_are_unique():
    with open(RAW_JSON, "r", encoding="utf-8") as handle:
        documents = json.load(handle)
    identifiers = [document["doc_id"] for document in documents]
    assert len(identifiers) == len(set(identifiers))


def test_raw_corpus_locations_are_inferred():
    """Metadata must be inferred per article, not hard-coded per source."""
    with open(RAW_JSON, "r", encoding="utf-8") as handle:
        documents = json.load(handle)

    locations = {document["location"] for document in documents}
    assert len(locations) >= 10, locations
    assert not any(
        word in location
        for location in locations
        for word in ("East", "West", "North", "South", "Central")
    )
    fallback = sum(1 for document in documents if document["location"] == "Indonesia")
    assert fallback < len(documents) * 0.4


def test_raw_corpus_csv_matches_json():
    with open(RAW_JSON, "r", encoding="utf-8") as handle:
        json_documents = json.load(handle)
    with open(RAW_CSV, "r", encoding="utf-8") as handle:
        csv_documents = list(csv.DictReader(handle))
    assert len(json_documents) == len(csv_documents)
    assert json_documents[0]["doc_id"] == csv_documents[0]["doc_id"]


def test_synthetic_catalog_module_is_gone():
    assert importlib.util.find_spec("crawler.data_catalog") is None


def test_base_spider_is_abstract():
    with pytest.raises(NotImplementedError):
        BaseSpider("example", "https://example.com").parse_article("", "")
