"""Metadata inference for crawled Indonesian tourism articles.

The previous crawler revision hard-coded ``location`` and ``category`` per
spider (for example every NativeIndonesia document became "Jawa Barat" and
"Wisata Alam"). This module derives both fields from the article URL, title,
and body so the corpus metadata reflects the actual document.
"""

from __future__ import annotations

import re
from typing import Iterable, Optional

# ---------------------------------------------------------------------------
# Location vocabulary
# ---------------------------------------------------------------------------

# Canonical province names. Used both directly and to resolve island slugs in
# indonesia.travel URLs.
PROVINCES = (
    "Aceh",
    "Sumatera Utara",
    "Sumatera Barat",
    "Riau",
    "Kepulauan Riau",
    "Jambi",
    "Bengkulu",
    "Sumatera Selatan",
    "Kepulauan Bangka Belitung",
    "Lampung",
    "Banten",
    "DKI Jakarta",
    "Jawa Barat",
    "Jawa Tengah",
    "D.I. Yogyakarta",
    "Jawa Timur",
    "Bali",
    "Nusa Tenggara Barat",
    "Nusa Tenggara Timur",
    "Kalimantan Barat",
    "Kalimantan Tengah",
    "Kalimantan Selatan",
    "Kalimantan Timur",
    "Kalimantan Utara",
    "Sulawesi Utara",
    "Sulawesi Tengah",
    "Sulawesi Selatan",
    "Sulawesi Tenggara",
    "Gorontalo",
    "Sulawesi Barat",
    "Maluku",
    "Maluku Utara",
    "Papua",
    "Papua Barat",
)

# Destination keywords mapped to a canonical location label. Order does not
# matter because the longest match wins; entries are matched case-insensitively
# on word boundaries.
LOCATION_KEYWORDS = {
    # Provinces
    **{province: province for province in PROVINCES},
    # Java
    "jakarta": "DKI Jakarta",
    "kepulauan seribu": "DKI Jakarta",
    "bandung": "Jawa Barat",
    "bogor": "Jawa Barat",
    "ciwidey": "Jawa Barat",
    "lembang": "Jawa Barat",
    "pangandaran": "Jawa Barat",
    "garut": "Jawa Barat",
    "sukabumi": "Jawa Barat",
    "cianjur": "Jawa Barat",
    "subang": "Jawa Barat",
    "karawang": "Jawa Barat",
    "purwakarta": "Jawa Barat",
    "tasikmalaya": "Jawa Barat",
    "cirebon": "Jawa Barat",
    "aneka tempat wisata bandung": "Jawa Barat",
    "yogyakarta": "D.I. Yogyakarta",
    "jogja": "D.I. Yogyakarta",
    "jogjakarta": "D.I. Yogyakarta",
    "bantul": "D.I. Yogyakarta",
    "sleman": "D.I. Yogyakarta",
    "gunungkidul": "D.I. Yogyakarta",
    "kulon progo": "D.I. Yogyakarta",
    "semarang": "Jawa Tengah",
    "solo": "Jawa Tengah",
    "surakarta": "Jawa Tengah",
    "magelang": "Jawa Tengah",
    "borobudur": "Jawa Tengah",
    "klaten": "Jawa Tengah",
    "dieng": "Jawa Tengah",
    "karimunjawa": "Jawa Tengah",
    "purwokerto": "Jawa Tengah",
    "banyumas": "Jawa Tengah",
    "tegal": "Jawa Tengah",
    "pekalongan": "Jawa Tengah",
    "salatiga": "Jawa Tengah",
    "surabaya": "Jawa Timur",
    "malang": "Jawa Timur",
    "batu": "Jawa Timur",
    "bromo": "Jawa Timur",
    "ijen": "Jawa Timur",
    "banyuwangi": "Jawa Timur",
    "probolinggo": "Jawa Timur",
    "jember": "Jawa Timur",
    "kediri": "Jawa Timur",
    "madiun": "Jawa Timur",
    "blitar": "Jawa Timur",
    "sidoarjo": "Jawa Timur",
    "gresik": "Jawa Timur",
    "lamongan": "Jawa Timur",
    "pacitan": "Jawa Timur",
    "trenggalek": "Jawa Timur",
    "tulungagung": "Jawa Timur",
    # Bali and Nusa Tenggara
    "denpasar": "Bali",
    "ubud": "Bali",
    "kuta": "Bali",
    "sanur": "Bali",
    "nusa dua": "Bali",
    "uluwatu": "Bali",
    "bedugul": "Bali",
    "singaraja": "Bali",
    "amed": "Bali",
    "lombok": "Nusa Tenggara Barat",
    "mataram": "Nusa Tenggara Barat",
    "gili": "Nusa Tenggara Barat",
    "sumbawa": "Nusa Tenggara Barat",
    "flores": "Nusa Tenggara Timur",
    "labuan bajo": "Nusa Tenggara Timur",
    "komodo": "Nusa Tenggara Timur",
    "kupang": "Nusa Tenggara Timur",
    "sumba": "Nusa Tenggara Timur",
    # Sumatra
    "medan": "Sumatera Utara",
    "danau toba": "Sumatera Utara",
    "toba": "Sumatera Utara",
    "bukit lawang": "Sumatera Utara",
    "berastagi": "Sumatera Utara",
    "samosir": "Sumatera Utara",
    "padang": "Sumatera Barat",
    "bukittinggi": "Sumatera Barat",
    "mentawai": "Sumatera Barat",
    "palembang": "Sumatera Selatan",
    "bandar lampung": "Lampung",
    "lampung": "Lampung",
    "bengkulu": "Bengkulu",
    "jambi": "Jambi",
    "pekanbaru": "Riau",
    "batam": "Kepulauan Riau",
    "bintan": "Kepulauan Riau",
    "belitung": "Kepulauan Bangka Belitung",
    "bangka": "Kepulauan Bangka Belitung",
    "banda aceh": "Aceh",
    "sabang": "Aceh",
    "lhokseumawe": "Aceh",
    # Kalimantan
    "pontianak": "Kalimantan Barat",
    "singkawang": "Kalimantan Barat",
    "banjarmasin": "Kalimantan Selatan",
    "banjarbaru": "Kalimantan Selatan",
    "samarinda": "Kalimantan Timur",
    "balikpapan": "Kalimantan Timur",
    "berau": "Kalimantan Timur",
    "tarakan": "Kalimantan Utara",
    "palangkaraya": "Kalimantan Tengah",
    # Sulawesi
    "makassar": "Sulawesi Selatan",
    "toraja": "Sulawesi Selatan",
    "manado": "Sulawesi Utara",
    "bunaken": "Sulawesi Utara",
    "bitung": "Sulawesi Utara",
    "palu": "Sulawesi Tengah",
    "kendari": "Sulawesi Tenggara",
    "wakatobi": "Sulawesi Tenggara",
    "gorontalo": "Gorontalo",
    "mamuju": "Sulawesi Barat",
    # Maluku and Papua
    "ambon": "Maluku",
    "ternate": "Maluku Utara",
    "raja ampat": "Papua Barat",
    "sorong": "Papua Barat",
    "jayapura": "Papua",
    "wamena": "Papua",
    "biak": "Papua",
}

# Island slugs used by indonesia.travel destination URLs.
ISLAND_LABELS = {
    "java": "Jawa",
    "sumatera": "Sumatera",
    "bali": "Bali",
    "nusa-tenggara": "Nusa Tenggara",
    "kalimantan": "Kalimantan",
    "sulawesi": "Sulawesi",
    "maluku": "Maluku",
    "papua": "Papua",
}

# English region slugs that indonesia.travel uses in place of a city name.
REGION_ALIASES = {
    "east java": "Jawa Timur",
    "central java": "Jawa Tengah",
    "west java": "Jawa Barat",
    "yogyakarta": "D.I. Yogyakarta",
    "jakarta": "DKI Jakarta",
    "north sumatra": "Sumatera Utara",
    "west sumatra": "Sumatera Barat",
    "south sumatra": "Sumatera Selatan",
    "north sulawesi": "Sulawesi Utara",
    "south sulawesi": "Sulawesi Selatan",
    "central sulawesi": "Sulawesi Tengah",
    "southeast sulawesi": "Sulawesi Tenggara",
    "west kalimantan": "Kalimantan Barat",
    "east kalimantan": "Kalimantan Timur",
    "south kalimantan": "Kalimantan Selatan",
    "central kalimantan": "Kalimantan Tengah",
    "north kalimantan": "Kalimantan Utara",
    "west nusa tenggara": "Nusa Tenggara Barat",
    "east nusa tenggara": "Nusa Tenggara Timur",
    "north maluku": "Maluku Utara",
    "west papua": "Papua Barat",
    "bangka belitung": "Kepulauan Bangka Belitung",
    "riau islands": "Kepulauan Riau",
}

# ---------------------------------------------------------------------------
# Category vocabulary
# ---------------------------------------------------------------------------

CATEGORY_BAHARI = "Wisata Bahari"
CATEGORY_ALAM = "Wisata Alam"
CATEGORY_BUDAYA = "Wisata Budaya"
CATEGORY_KULINER = "Wisata Kuliner"
CATEGORY_BUATAN = "Wisata Buatan"
CATEGORY_UMUM = "Wisata Umum"

CATEGORY_RULES = (
    (CATEGORY_KULINER, (
        "kuliner", "makanan khas", "restoran", "rumah makan", "kafe", "kopi",
        "sate", "rendang", "gepuk", "oleh-oleh", "jajanan",
    )),
    (CATEGORY_BAHARI, (
        "pantai", "pulau", "bahari", "snorkeling", "diving", "menyelam",
        "terumbu karang", "laut", "pesisir", "surfing", "pantai pasir",
    )),
    (CATEGORY_BUDAYA, (
        "candi", "museum", "sejarah", "budaya", "adat", "tradisi", "situs",
        "keraton", "istana", "masjid", "gereja", "pura", "vihara", "klenteng",
    )),
    (CATEGORY_BUATAN, (
        "waterpark", "water park", "taman bermain", "theme park", "kebun binatang",
        "dufan", "trans studio", "kolam renang", "wahana",
    )),
    (CATEGORY_ALAM, (
        "curug", "air terjun", "gunung", "danau", "hutan", "alam", "bukit",
        "kawah", "sungai", "lembah", "gua", "goa", "savana", "perbukitan",
        "agrowisata", "kebun teh", "hutan lindung", "taman nasional",
    )),
)


def _normalize(text: str) -> str:
    """Lowercase text and collapse separators for keyword matching."""
    return re.sub(r"[\s_\-/]+", " ", (text or "").lower()).strip()


def _build_location_lookup() -> dict[str, str]:
    """Normalize keyword keys once so matching is case-insensitive.

    ``LOCATION_KEYWORDS`` holds title-case province names ("Jawa Barat"), while
    article text is lowercased before matching, so keys are normalized here and
    augmented with common spellings that differ only by punctuation.
    """
    lookup = {_normalize(key): value for key, value in LOCATION_KEYWORDS.items()}
    lookup.update(
        {
            "di yogyakarta": "D.I. Yogyakarta",
            "daerah istimewa yogyakarta": "D.I. Yogyakarta",
            "jogja istimewa": "D.I. Yogyakarta",
            "dki jakarta": "DKI Jakarta",
            "jakarta raya": "DKI Jakarta",
            "bangka belitung": "Kepulauan Bangka Belitung",
            "kepulauan seribu": "DKI Jakarta",
            "nusa tenggara barat": "Nusa Tenggara Barat",
            "nusa tenggara timur": "Nusa Tenggara Timur",
        }
    )
    return lookup


_LOCATION_LOOKUP = _build_location_lookup()


def infer_location(
    url: str = "",
    title: str = "",
    content: str = "",
    fallback: str = "Indonesia",
) -> str:
    """Infer the destination location for an article.

    Resolution order: indonesia.travel URL path, title keywords, URL slug
    keywords, then the first 600 characters of body text. Returns ``fallback``
    when nothing matches.
    """
    if "indonesia.travel" in url:
        from_url = _location_from_indonesia_travel_url(url)
        if from_url:
            return from_url

    candidates: Iterable[str] = (
        title,
        url.rsplit("/", 2)[-2] if url.endswith("/") else url.rsplit("/", 1)[-1],
        content[:600],
    )
    for text in candidates:
        normalized = _normalize(text)
        if not normalized:
            continue
        matches = [
            keyword
            for keyword in _LOCATION_LOOKUP
            if re.search(rf"(?<![a-z]){re.escape(keyword)}(?![a-z])", normalized)
        ]
        if matches:
            best = max(matches, key=len)
            return _LOCATION_LOOKUP[best]
    return fallback


def _location_from_indonesia_travel_url(url: str) -> Optional[str]:
    """Resolve location from an indonesia.travel destination URL path."""
    match = re.search(
        r"indonesia\.travel/[a-z]{2}/[a-z-]+/destination/([a-z-]+)/([a-z-]+)/",
        url,
    )
    if not match:
        return None
    island_slug, city_slug = match.groups()
    city_slug_text = _normalize(city_slug)
    if city_slug_text in REGION_ALIASES:
        return REGION_ALIASES[city_slug_text]
    if city_slug_text in _LOCATION_LOOKUP:
        return _LOCATION_LOOKUP[city_slug_text]
    city = city_slug.replace("-", " ").title()
    island = ISLAND_LABELS.get(island_slug)
    if island and island.lower() != city.lower():
        return f"{city}, {island}"
    return city


def infer_category(
    title: str = "",
    content: str = "",
    fallback: str = CATEGORY_UMUM,
) -> str:
    """Infer the tourism category from title and body keywords."""
    primary = _normalize(title)
    secondary = _normalize(content[:1200])

    for category, keywords in CATEGORY_RULES:
        if any(keyword in primary for keyword in keywords):
            return category
    for category, keywords in CATEGORY_RULES:
        if any(keyword in secondary for keyword in keywords):
            return category
    return fallback
