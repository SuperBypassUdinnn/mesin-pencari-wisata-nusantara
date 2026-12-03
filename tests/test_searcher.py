from collections import UserDict
from unittest.mock import MagicMock

import pytest

from backend.app.api.schemas import SearchResultItem
from backend.app.engine.searcher import (
    _extract_hits,
    _total_hits,
    build_search_query,
    format_search_hit,
    search_documents,
)


class FakeMappingResponse:
    """Minimal stand-in for an elasticsearch-py indices.get_mapping response."""

    def __init__(self, body):
        self.body = body

    def get(self, key, default=None):
        return self.body.get(key, default)


def _custom_mapping_response(with_lm_fields: bool) -> FakeMappingResponse:
    """Build a wisata_custom mapping with or without the .lm sub-fields."""
    title = {"type": "text", "analyzer": "whitespace"}
    title_pre = {"type": "text", "analyzer": "whitespace"}
    content = {"type": "text", "analyzer": "whitespace"}
    if with_lm_fields:
        lm = {"type": "text", "analyzer": "whitespace"}
        title["fields"] = {"lm": dict(lm)}
        title_pre["fields"] = {"lm": dict(lm)}
        content["fields"] = {"lm": dict(lm)}
    return FakeMappingResponse(
        {
            "wisata_custom": {
                "mappings": {
                    "properties": {
                        "title": title,
                        "title_preprocessed": title_pre,
                        "content_preprocessed": content,
                    }
                }
            }
        }
    )


def _single_hit_response() -> dict:
    return {
        "hits": {
            "total": {"value": 1, "relation": "eq"},
            "hits": [
                {
                    "_id": "wisata_001",
                    "_score": 2.5,
                    "_source": {"title": "Pantai Kuta", "content": "pasir putih"},
                }
            ],
        }
    }


def test_search_documents_lm_raises_on_stale_mapping():
    """A mapping without .lm sub-fields would silently return zero hits."""
    es_client = MagicMock()
    es_client.indices.get_mapping.return_value = _custom_mapping_response(
        with_lm_fields=False
    )

    with pytest.raises(ValueError, match="seed --recreate"):
        search_documents(es_client, "pantai", "lm_dirichlet", top_k=3)

    es_client.search.assert_not_called()


def test_search_documents_lm_runs_when_mapping_has_lm_fields():
    es_client = MagicMock()
    es_client.indices.get_mapping.return_value = _custom_mapping_response(
        with_lm_fields=True
    )
    es_client.search.return_value = _single_hit_response()

    result = search_documents(es_client, "pantai", "lm_dirichlet", top_k=3)

    assert result["total"] == 1
    assert result["results"][0]["doc_id"] == "wisata_001"


def test_search_documents_fail_open_when_mapping_unreadable():
    """Unreadable mappings must not block searches (mock clients, outages)."""
    es_client = MagicMock()
    es_client.indices.get_mapping.side_effect = RuntimeError("mapping read failed")
    es_client.search.return_value = _single_hit_response()

    result = search_documents(es_client, "pantai", "lm_dirichlet", top_k=3)

    assert result["total"] == 1
    assert result["results"][0]["doc_id"] == "wisata_001"


class FakeObjectApiResponse:
    """Minimal stand-in for elasticsearch-py 8.x/9.x ObjectApiResponse."""

    def __init__(self, body):
        self.body = body

    def get(self, key, default=None):
        return self.body.get(key, default)

    def __getitem__(self, key):
        return self.body[key]


def test_build_search_query_bm25_vs_lm_vs_baseline():
    q_bm25 = build_search_query(query_text="pantai pasir putih", model="bm25", top_k=10)
    assert q_bm25["index"] == "wisata_custom"
    assert q_bm25["body"]["query"]["multi_match"]["fields"] == [
        "title_preprocessed",
        "content_preprocessed",
    ]

    q_lm = build_search_query(query_text="pantai pasir putih", model="lm_dirichlet", top_k=10)
    assert q_lm["index"] == "wisata_custom"
    assert q_lm["body"]["query"]["multi_match"]["fields"] == [
        "title_preprocessed.lm",
        "content_preprocessed.lm",
    ]

    q_baseline = build_search_query(query_text="pantai pasir putih", model="baseline", top_k=10)
    assert q_baseline["index"] == "wisata_baseline"
    assert "content" in str(q_baseline["body"])


def test_format_search_hit():
    mock_hit = {
        "_id": "wisata_001",
        "_score": 12.45,
        "_source": {
            "title": "Pantai Kuta Bali",
            "content": "Pantai pasir putih dengan pemandangan matahari terbenam yang memukau...",
            "url": "https://example.com/pantai-kuta",
            "source": "nativeindonesia",
            "location": "Bali",
            "category": "Wisata Bahari",
        },
        "highlight": {"content": ["Pantai <em>pasir putih</em> dengan pemandangan..."]},
    }
    formatted = format_search_hit(mock_hit, rank=1)
    assert formatted["doc_id"] == "wisata_001"
    assert formatted["rank"] == 1
    assert formatted["score"] == 12.45
    assert formatted["title"] == "Pantai Kuta Bali"
    assert "snippet" in formatted


def test_format_search_hit_doc_id_fallback_to_source():
    hit_without_id = {
        "_score": 8.5,
        "_source": {
            "doc_id": "corpus_042",
            "title": "Candi Borobudur",
            "content": "Candi Buddha terbesar di dunia yang terletak di Magelang.",
        },
    }
    formatted = format_search_hit(hit_without_id, rank=2)
    assert formatted["doc_id"] == "corpus_042"

    hit_with_empty_id = {
        "_id": "",
        "_score": 5.0,
        "_source": {"title": "Danau Toba", "content": "Danau vulkanik di Sumatera Utara."},
    }
    assert format_search_hit(hit_with_empty_id, rank=3)["doc_id"] == ""


def test_extract_hits_and_total_hits_with_object_api_response():
    payload = {
        "hits": {
            "total": {"value": 42, "relation": "eq"},
            "hits": [
                {"_id": "doc_1", "_score": 9.1, "_source": {"title": "Pantai Kuta"}},
                {"_id": "doc_2", "_score": 7.4, "_source": {"title": "Pantai Sanur"}},
            ],
        }
    }
    fake_resp = FakeObjectApiResponse(payload)
    assert not isinstance(fake_resp, dict)

    hits = _extract_hits(fake_resp)
    assert len(hits) == 2
    assert hits[0]["_id"] == "doc_1"
    assert _total_hits(fake_resp) == 42

    # ES 7.x integer total and dict()-convertible mapping without .body
    es7_mapping = UserDict({"hits": {"total": 7, "hits": [{"_id": "doc_7"}]}})
    assert _extract_hits(es7_mapping) == [{"_id": "doc_7"}]
    assert _total_hits(es7_mapping) == 7

    # Non-mapping responses degrade cleanly to empty/zero
    assert _extract_hits(None) == []
    assert _total_hits(None) == 0


def test_search_documents_with_object_api_response():
    mock_es = MagicMock()
    mock_es.search.return_value = FakeObjectApiResponse(
        {
            "hits": {
                "total": {"value": 2, "relation": "eq"},
                "hits": [
                    {
                        "_id": "wisata_001",
                        "_score": 11.2,
                        "_source": {
                            "title": "Pantai Kuta Bali",
                            "content": "Pantai pasir putih di Bali.",
                            "url": "https://example.com/kuta",
                            "source": "nativeindonesia",
                            "location": "Bali",
                            "category": "Wisata Bahari",
                        },
                        "highlight": {"title": ["<em>Pantai</em> Kuta Bali"]},
                    },
                    {
                        "_id": "wisata_002",
                        "_score": 8.9,
                        "_source": {
                            "title": "Pantai Sanur",
                            "content": "Pantai tenang untuk matahari terbit.",
                            "url": "https://example.com/sanur",
                            "source": "nativeindonesia",
                            "location": "Bali",
                            "category": "Wisata Bahari",
                        },
                    },
                ],
            }
        }
    )

    result = search_documents(mock_es, query="pantai bali", model="bm25", top_k=5)
    assert result["total"] == 2
    assert len(result["results"]) == 2
    assert result["results"][0]["doc_id"] == "wisata_001"
    assert result["results"][0]["rank"] == 1
    assert result["results"][1]["doc_id"] == "wisata_002"
    assert result["results"][1]["rank"] == 2


def test_search_result_item_schema_doc_id():
    item = SearchResultItem(doc_id="wisata_001", rank=1, title="Pantai Kuta")
    assert item.doc_id == "wisata_001"
    assert item.model_dump()["doc_id"] == "wisata_001"

    default_item = SearchResultItem(rank=1, title="Pantai Sanur")
    assert default_item.doc_id == ""
