"""Ranked retrieval engine for the wisata search engine.

Consumes a preprocessed query and an Elasticsearch client and produces ranked
retrieval results across three retrieval models:

- bm25:      Okapi BM25 (k1=1.2, b=0.75) over wisata_custom, match/multi-match
             on title and content_preprocessed.
- lm_dirichlet: Language model with Dirichlet smoothing (mu=500, tuned on
             the ground truth queries) over wisata_custom, where the
             custom_lm_dirichlet similarity is configured in the index
             settings.
- baseline:  Standard BM25 over wisata_baseline, match/multi-match on raw
             title and content using the standard analyzer.

Provides search_documents() which handles query preprocessing for
wisata_custom, server latency measurement in milliseconds, hit formatting with
doc_id, rank, score, title, snippet, metadata badges, and URL, plus snippet
fallback to the raw content when Elasticsearch returns no highlight.
"""

from __future__ import annotations

import time
from typing import Any, List

from backend.app.engine.preprocessor import preprocess_text

# ---------------------------------------------------------------------------
# Index names (shared with the indexer module)
# ---------------------------------------------------------------------------

INDEX_CUSTOM = "wisata_custom"
INDEX_BASELINE = "wisata_baseline"

# ---------------------------------------------------------------------------
# Retrieval model identifiers
# ---------------------------------------------------------------------------

MODEL_BM25 = "bm25"
MODEL_LM_DIRICHLET = "lm_dirichlet"
MODEL_BASELINE = "baseline"

_CUSTOM_MODELS = {MODEL_BM25, MODEL_LM_DIRICHLET}

# ---------------------------------------------------------------------------
# Highlighting configuration
# ---------------------------------------------------------------------------

HIGHLIGHT_PRE_TAG = "<em>"
HIGHLIGHT_POST_TAG = "</em>"

# Fallback snippet length (characters) used when no highlight is returned.
SNIPPET_FALLBACK_CHARS = 200


def _index_for_model(model: str) -> str:
    """Resolve the target Elasticsearch index for a retrieval model."""
    normalized = model.lower()
    if normalized in _CUSTOM_MODELS:
        return INDEX_CUSTOM
    if normalized == MODEL_BASELINE:
        return INDEX_BASELINE
    raise ValueError(f"Unsupported retrieval model: {model}")


def _highlight_config(fields: List[str]) -> dict:
    """Build the Elasticsearch highlight block using <em> emphasis tags."""
    return {
        "pre_tags": [HIGHLIGHT_PRE_TAG],
        "post_tags": [HIGHLIGHT_POST_TAG],
        "fields": {field: {} for field in fields},
    }


def build_search_query(query_text: str, model: str, top_k: int = 10) -> dict:
    """Build an Elasticsearch search request for a retrieval model.

    Returns a dict with "index" (target index name) and "body" (request body
    suitable for es_client.search(index=..., body=...)).

    For bm25 the query runs on wisata_custom against title_preprocessed and
    content_preprocessed (custom_bm25). For lm_dirichlet it targets the .lm
    sub-fields on wisata_custom (custom_lm_dirichlet). For baseline it runs on
    wisata_baseline against raw title and content.
    """
    index_name = _index_for_model(model)
    normalized = model.lower()

    if normalized == MODEL_LM_DIRICHLET:
        search_fields = ["title_preprocessed.lm", "content_preprocessed.lm"]
        highlight_fields = ["title_preprocessed", "content_preprocessed"]
    elif index_name == INDEX_CUSTOM:
        search_fields = ["title_preprocessed", "content_preprocessed"]
        highlight_fields = search_fields
    else:
        search_fields = ["title", "content"]
        highlight_fields = search_fields

    highlight = _highlight_config(highlight_fields)
    if normalized == MODEL_LM_DIRICHLET:
        highlight["require_field_match"] = False

    body = {
        "query": {
            "multi_match": {
                "query": query_text,
                "fields": search_fields,
            }
        },
        "size": top_k,
        "highlight": highlight,
    }

    return {"index": index_name, "body": body}


def _response_body(response: Any) -> dict:
    """Return the decoded body of an Elasticsearch response.

    elasticsearch-py 8.x/9.x return ObjectApiResponse, which is not a dict
    subclass but exposes the decoded payload on .body and supports dict().
    """
    if isinstance(response, dict):
        return response
    body = getattr(response, "body", None)
    if isinstance(body, dict):
        return body
    try:
        converted = dict(response)
    except (TypeError, ValueError):
        return {}
    return converted if isinstance(converted, dict) else {}


def _extract_hits(response: Any) -> List[dict]:
    """Extract the hit list from an Elasticsearch search response."""
    payload = _response_body(response)
    hits_wrapper = payload.get("hits", {})
    if not isinstance(hits_wrapper, dict):
        return []
    hits = hits_wrapper.get("hits", [])
    return hits if isinstance(hits, list) else []


def _total_hits(response: Any) -> int:
    """Read the total hit count, tolerant of ES 7.x int and ES 8.x/9.x dict forms."""
    payload = _response_body(response)
    hits_wrapper = payload.get("hits", {})
    if not isinstance(hits_wrapper, dict):
        return 0
    total = hits_wrapper.get("total", 0)
    if isinstance(total, dict):
        return int(total.get("value", 0) or 0)
    return int(total or 0)


def _mapping_properties(es_client, index_name: str) -> dict:
    """Return the index mapping properties, or {} when the mapping is unreadable.

    The guard deliberately fails open: an unreadable mapping (mock clients,
    transient cluster errors) must never block a search, because the guard
    exists to explain empty results, not to gate availability.
    """
    try:
        payload = _response_body(es_client.indices.get_mapping(index=index_name))
        mappings = payload.get(index_name, {}).get("mappings", {})
        properties = mappings.get("properties", {})
        return properties if isinstance(properties, dict) else {}
    except Exception:
        return {}


def _missing_search_fields(es_client, index_name: str, fields: List[str]) -> List[str]:
    """Return dotted sub-fields from `fields` that the index mapping does not define.

    Elasticsearch silently matches nothing for multi_match fields that do not
    exist in the mapping, so a searcher/index version mismatch shows up as an
    empty result set instead of an error. The guard fails open: when the
    mapping cannot be read, nothing is reported missing.
    """
    dotted = [field for field in fields if "." in field]
    if not dotted:
        return []
    properties = _mapping_properties(es_client, index_name)
    if not properties:
        return []
    missing = []
    for field in dotted:
        base, sub_field = field.split(".", 1)
        defined = properties.get(base, {}).get("fields", {})
        if sub_field not in defined:
            missing.append(field)
    return missing


def _extract_snippet(highlight: dict, source: dict) -> str:
    """Return the first highlighted fragment, falling back to raw content."""
    if isinstance(highlight, dict):
        for fragments in highlight.values():
            if isinstance(fragments, list) and fragments:
                return str(fragments[0])
    content = source.get("content") or source.get("content_preprocessed", "")
    if content:
        return str(content)[:SNIPPET_FALLBACK_CHARS]
    return ""


def format_search_hit(hit: dict, rank: int) -> dict:
    """Format a single Elasticsearch hit into a ranked result dict.

    Keys: doc_id, rank, score, title, snippet, url, badges (source, location,
    category). The snippet comes from the highlight fragment when available,
    otherwise from a fallback slice of the document content.
    """
    if not isinstance(hit, dict):
        hit = {}
    source = hit.get("_source", {})
    if not isinstance(source, dict):
        source = {}
    highlight = hit.get("highlight", {})
    if not isinstance(highlight, dict):
        highlight = {}

    return {
        "doc_id": hit.get("_id") or source.get("doc_id") or "",
        "rank": rank,
        "score": hit.get("_score"),
        "title": source.get("title", ""),
        "snippet": _extract_snippet(highlight, source),
        "url": source.get("url", ""),
        "badges": {
            "source": source.get("source", ""),
            "location": source.get("location", ""),
            "category": source.get("category", ""),
        },
    }


def search_documents(
    es_client,
    query: str,
    model: str,
    top_k: int = 10,
    preprocessed: bool = True,
) -> dict:
    """Execute a search and return ranked results with latency.

    For wisata_custom targets the incoming query is preprocessed with
    preprocess_text() before being sent to Elasticsearch (when preprocessed is
    True). Server execution latency is measured in milliseconds around the
    es_client.search() call, so the method works with both real and mock
    clients in unit tests.

    Returns a dict with query, model, index, top_k, latency_ms, total, and
    results (list of formatted hit dicts).
    """
    index_name = _index_for_model(model)

    effective_query = query
    if index_name == INDEX_CUSTOM and preprocessed:
        effective_query = preprocess_text(query)

    request = build_search_query(effective_query, model, top_k=top_k)
    body = request["body"]

    missing_fields = _missing_search_fields(
        es_client, index_name, body["query"]["multi_match"]["fields"]
    )
    if missing_fields:
        raise ValueError(
            f"Index '{index_name}' is missing the field(s) {', '.join(missing_fields)} "
            f"required by the '{model}' model. Rebuild the indexes with: "
            f"python -m backend.app.engine.seed --recreate"
        )

    start_time = time.perf_counter()
    response = es_client.search(index=index_name, body=body)
    latency_ms = (time.perf_counter() - start_time) * 1000.0

    hits = _extract_hits(response)
    total = _total_hits(response)
    results = [
        format_search_hit(hit, rank=position + 1)
        for position, hit in enumerate(hits)
    ]

    return {
        "query": query,
        "model": model,
        "index": index_name,
        "top_k": top_k,
        "latency_ms": round(latency_ms, 4),
        "total": total,
        "results": results,
    }
