"""Crawler execution runner for the Indonesian tourism search engine.

Runs the three live spiders (NativeIndonesia, Indonesia.travel,
AnekaTempatWisata) against their harvested URL pools, then persists the raw
corpus as JSON and CSV under ``data/raw/``.

Each spider crawls its own host sequentially with a polite delay; the three
hosts run concurrently because they are independent origins. No document text
is generated locally: every row is parsed from a fetched HTML page.

Usage::

    python3 -m crawler.run_crawler
    python3 -m crawler.run_crawler --per-source 300 250 200
    python3 -m crawler.run_crawler --per-source 20 20 20 --workers 1
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from crawler.spiders import SPIDER_CLASSES
from crawler.spiders.base_spider import load_url_pools

REPO_ROOT = Path(__file__).resolve().parents[1]

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

RAW_DIR = REPO_ROOT / "data" / "raw"
RAW_JSON = RAW_DIR / "corpus_raw.json"
RAW_CSV = RAW_DIR / "corpus_raw.csv"

FIELDNAMES = ["doc_id", "title", "content", "url", "source", "location", "category"]


def save_raw_corpus(documents: List[Dict[str, Any]]) -> None:
    """Save raw documents into JSON and CSV files."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    with open(RAW_JSON, "w", encoding="utf-8") as handle:
        json.dump(documents, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    logger.info("Saved %d raw documents to %s", len(documents), RAW_JSON)

    with open(RAW_CSV, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        for doc in documents:
            writer.writerow({key: doc.get(key, "") for key in FIELDNAMES})
    logger.info("Saved %d raw documents to %s", len(documents), RAW_CSV)


def _crawl_one(spider_class, limit: int) -> Tuple[str, List[Dict[str, Any]]]:
    """Crawl a single source and return its source name and documents."""
    spider = spider_class()
    documents = spider.crawl(limit=limit)
    return spider.SOURCE_NAME, documents


def run_crawler(
    per_source: Optional[Dict[str, int]] = None,
    workers: int = 3,
) -> int:
    """Execute all spiders against live pages and write the raw corpus."""
    pools = load_url_pools()
    quotas: Dict[str, int] = {}
    for spider_class in SPIDER_CLASSES:
        source = spider_class.SOURCE_NAME
        available = len(pools.get(source, []))
        requested = per_source.get(source, available) if per_source else available
        quotas[source] = min(requested, available)
        logger.info(
            "Source %s: %d URLs available, crawling %d",
            source,
            available,
            quotas[source],
        )

    collected: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(
        max_workers=max(1, min(workers, len(SPIDER_CLASSES)))
    ) as pool:
        futures = {
            pool.submit(
                _crawl_one, spider_class, quotas[spider_class.SOURCE_NAME]
            ): spider_class.SOURCE_NAME
            for spider_class in SPIDER_CLASSES
            if quotas.get(spider_class.SOURCE_NAME, 0) > 0
        }
        for future in as_completed(futures):
            source = futures[future]
            try:
                _, documents = future.result()
            except Exception as exc:
                logger.error("Spider %s failed: %s", source, exc)
                continue
            collected.extend(documents)
            logger.info("Spider %s produced %d documents", source, len(documents))

    # Assign globally unique sequential identifiers.
    formatted: List[Dict[str, Any]] = []
    for index, doc in enumerate(collected, start=1):
        document = dict(doc)
        document["doc_id"] = f"wisata_raw_{index:04d}"
        formatted.append(document)

    if not formatted:
        logger.error("Crawl produced no documents; existing corpus left untouched")
        return 1

    source_stats: Dict[str, int] = {}
    category_stats: Dict[str, int] = {}
    for doc in formatted:
        source_stats[doc["source"]] = source_stats.get(doc["source"], 0) + 1
        category_stats[doc["category"]] = category_stats.get(doc["category"], 0) + 1

    logger.info("Corpus collection summary: %d documents", len(formatted))
    for source, count in sorted(source_stats.items()):
        logger.info("  source %s: %d", source, count)
    for category, count in sorted(category_stats.items()):
        logger.info("  category %s: %d", category, count)

    save_raw_corpus(formatted)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Crawl live Indonesian tourism portals into data/raw/."
    )
    parser.add_argument(
        "--per-source",
        nargs=3,
        type=int,
        metavar=("NATIVE", "INDONESIATRAVEL", "ANEKA"),
        help="Maximum documents to crawl per source (default: whole pool)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=3,
        help="Concurrent source workers (default: 3, one per host)",
    )
    args = parser.parse_args(argv)

    per_source = None
    if args.per_source:
        per_source = dict(
            zip((cls.SOURCE_NAME for cls in SPIDER_CLASSES), args.per_source)
        )

    return run_crawler(per_source=per_source, workers=args.workers)


if __name__ == "__main__":
    sys.exit(main())
