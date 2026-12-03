"""Harvest real article URLs from the live XML sitemaps of each source.

The crawler does not invent URLs. Every entry in ``crawler/url_pools.json`` is
collected from a sitemap published by the source itself, filtered to the
Indonesian-language article pages, and stored with provenance metadata.

Usage::

    python3 -m crawler.sitemap_harvester
    python3 -m crawler.sitemap_harvester --per-source 300 250 200
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Dict, List, Optional

import requests

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = REPO_ROOT / "crawler" / "url_pools.json"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "WisataNusantaraBot/1.0 (Kelompok 10 Educational IR Project)"
)

SITEMAP_INDEXES = {
    "nativeindonesia": "https://nativeindonesia.com/sitemap.xml",
    "indonesiatravel": "https://www.indonesia.travel/sitemap.xml",
    "anekatempatwisata": "https://anekatempatwisata.com/wp-sitemap.xml",
}

# Path fragments that identify non-article pages on WordPress sites.
NON_ARTICLE_SLUGS = (
    "privacy-policy",
    "disclaimer",
    "contact",
    "tentang",
    "about",
    "sitemap",
    "kebijakan",
    "redaksi",
    "author",
    "category",
    "tag",
    "wp-content",
    "feed",
)

_LOC_RE = re.compile(r"<loc>\s*(.*?)\s*</loc>", re.IGNORECASE)


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept": "application/xml,text/xml;q=0.9,*/*;q=0.8",
        }
    )
    return session


def fetch_locs(session: requests.Session, url: str, timeout: int = 30) -> List[str]:
    """Return every ``<loc>`` entry of an XML sitemap."""
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    return [loc.strip() for loc in _LOC_RE.findall(response.text)]


def _is_article_slug(url: str, allowed_depth: Optional[int] = None) -> bool:
    """Reject listing pages, feeds, and non-article utility pages."""
    path = url.split("://", 1)[-1]
    path = path[path.find("/") + 1 :] if "/" in path else ""
    segments = [segment for segment in path.split("/") if segment]
    if not segments:
        return False
    if allowed_depth is not None and len(segments) != allowed_depth:
        return False
    slug = segments[-1].lower()
    return not any(token in slug for token in NON_ARTICLE_SLUGS)


def harvest_nativeindonesia(
    session: requests.Session, limit: int
) -> List[str]:
    """Collect NativeIndonesia post URLs from its four post sitemaps."""
    sub_sitemaps = [
        loc
        for loc in fetch_locs(session, SITEMAP_INDEXES["nativeindonesia"])
        if "post-type-post" in loc
    ]
    urls: List[str] = []
    seen = set()
    for sitemap in sub_sitemaps:
        for url in fetch_locs(session, sitemap):
            if url in seen or not _is_article_slug(url, allowed_depth=1):
                continue
            seen.add(url)
            urls.append(url)
            if len(urls) >= limit:
                return urls
    return urls


def harvest_indonesiatravel(
    session: requests.Session, limit: int
) -> List[str]:
    """Collect Indonesian-language destination and travel-idea articles."""
    destinations = fetch_locs(
        session, "https://www.indonesia.travel/sitemap.destinations.xml"
    )
    travel_ideas = fetch_locs(
        session, "https://www.indonesia.travel/sitemap.travel-ideas.xml"
    )

    destination_urls = [
        url
        for url in destinations
        if "/id/id/destination/" in url and _is_article_slug(url, allowed_depth=6)
    ]
    idea_urls = [
        url
        for url in travel_ideas
        if "/id/id/travel-ideas/" in url and _is_article_slug(url, allowed_depth=5)
    ]

    # Reserve a quarter of the quota for travel-idea long-form articles.
    idea_quota = min(len(idea_urls), max(limit // 4, 1))
    destination_quota = limit - idea_quota

    selected: List[str] = []
    seen = set()
    for url in destination_urls[:destination_quota] + idea_urls[:idea_quota]:
        if url not in seen:
            seen.add(url)
            selected.append(url)
    return selected[:limit]


def harvest_anekatempatwisata(
    session: requests.Session, limit: int
) -> List[str]:
    """Collect AnekaTempatWisata post URLs from the Yoast post sitemap."""
    post_sitemap = next(
        (
            loc
            for loc in fetch_locs(session, SITEMAP_INDEXES["anekatempatwisata"])
            if loc.endswith("post-sitemap.xml")
        ),
        None,
    )
    if not post_sitemap:
        return []
    urls: List[str] = []
    for url in fetch_locs(session, post_sitemap):
        if _is_article_slug(url, allowed_depth=1) and url not in urls:
            urls.append(url)
            if len(urls) >= limit:
                break
    return urls


HARVESTERS = {
    "nativeindonesia": harvest_nativeindonesia,
    "indonesiatravel": harvest_indonesiatravel,
    "anekatempatwisata": harvest_anekatempatwisata,
}


def harvest_all(
    per_source: Dict[str, int], session: Optional[requests.Session] = None
) -> Dict[str, object]:
    """Harvest every configured source and return the pool document."""
    active_session = session or _session()
    pools: Dict[str, object] = {}
    meta: Dict[str, object] = {
        "harvested_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "sitemap_indexes": SITEMAP_INDEXES,
        "sources": {},
    }

    for source, harvester in HARVESTERS.items():
        limit = per_source.get(source, 0)
        if limit <= 0:
            continue
        logger.info("Harvesting %s (limit=%d)", source, limit)
        urls = harvester(active_session, limit)
        pools[source] = urls
        meta["sources"][source] = {
            "requested": limit,
            "collected": len(urls),
            "sitemap": SITEMAP_INDEXES[source],
        }
        logger.info("Collected %d URLs for %s", len(urls), source)

    pools["_meta"] = meta
    return pools


def write_pools(pools: Dict[str, object], output: Path) -> None:
    """Write the pool document as UTF-8 JSON with a trailing newline."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", encoding="utf-8") as handle:
        json.dump(pools, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Harvest live article URLs from tourism portal sitemaps."
    )
    parser.add_argument(
        "--per-source",
        nargs=3,
        type=int,
        metavar=("NATIVE", "INDONESIATRAVEL", "ANEKA"),
        default=(300, 250, 200),
        help="URL quota per source (default: 300 250 200)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
    )

    quotas = dict(zip(HARVESTERS.keys(), args.per_source))
    try:
        pools = harvest_all(quotas)
    except requests.RequestException as exc:
        logger.error("Sitemap harvest failed: %s", exc)
        return 1

    total = sum(len(value) for key, value in pools.items() if not key.startswith("_"))
    if total == 0:
        logger.error("No URLs harvested; refusing to overwrite %s", args.output)
        return 1

    write_pools(pools, args.output)
    logger.info("Wrote %d URLs to %s", total, args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
