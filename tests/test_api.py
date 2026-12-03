"""FastAPI REST API endpoint tests for the wisata search engine backend.

These tests exercise the API layer with mocked Elasticsearch and mocked engine
functions so they run deterministically without a live search cluster.
"""

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "mesin-pencari-wisata-nusantara"
    assert data["group"] == "Kelompok 10"


def test_cors_allows_frontend_origin():
    response = client.get(
        "/api/health",
        headers={"Origin": "http://localhost:3000"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_cors_allows_docker_frontend_origin():
    response = client.get(
        "/api/health",
        headers={"Origin": "http://frontend:3000"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://frontend:3000"


@patch("backend.app.api.routes.get_es_client")
def test_search_endpoint(mock_get_es):
    mock_es = MagicMock()
    mock_get_es.return_value = mock_es
    with patch("backend.app.api.routes.search_documents") as mock_search:
        mock_search.return_value = {
            "query": "pantai bali",
            "model": "bm25",
            "latency_ms": 15.2,
            "total_hits": 1,
            "results": [
                {"rank": 1, "score": 10.5, "title": "Pantai Kuta", "url": "https://example.com"}
            ],
        }
        response = client.get("/api/search?q=pantai+bali&model=bm25")
        assert response.status_code == 200
        data = response.json()
        assert data["total_hits"] == 1
        assert len(data["results"]) == 1
        assert data["results"][0]["title"] == "Pantai Kuta"


@patch("backend.app.api.routes.get_es_client")
@patch("backend.app.api.routes.search_documents")
def test_search_endpoint_dual_maps_stale_mapping_error(mock_search, mock_get_es):
    """The split view must surface a stale-index error, not drop hits silently."""
    mock_get_es.return_value = MagicMock()
    mock_search.side_effect = ValueError(
        "Index 'wisata_custom' is missing the field(s) title.lm, "
        "content_preprocessed.lm required by the 'lm_dirichlet' model. "
        "Rebuild the indexes with: python -m backend.app.engine.seed --recreate"
    )

    response = client.get("/api/search?q=pantai&model=both")

    assert response.status_code == 400
    assert "seed --recreate" in response.json()["detail"]


@patch("backend.app.api.routes.get_es_client")
@patch("backend.app.api.routes.search_documents")
def test_search_endpoint_single_maps_stale_mapping_error(mock_search, mock_get_es):
    """The single-model path surfaces the same stale-index remedy."""
    mock_get_es.return_value = MagicMock()
    mock_search.side_effect = ValueError(
        "Index 'wisata_custom' is missing the field(s) title.lm required by the "
        "'lm_dirichlet' model. Rebuild the indexes with: "
        "python -m backend.app.engine.seed --recreate"
    )

    response = client.get("/api/search?q=pantai&model=lm_dirichlet")

    assert response.status_code == 400
    assert "seed --recreate" in response.json()["detail"]


@patch("backend.app.api.routes.get_es_client")
@patch("backend.app.api.routes.expand_query")
@patch("backend.app.api.routes.search_documents")
def test_search_endpoint_with_expansion(mock_search, mock_expand, mock_get_es):
    mock_get_es.return_value = MagicMock()
    mock_expand.return_value = {
        "original": "pantai bali",
        "expanded": "pantai bali bahari laut",
        "has_expansion": True,
        "added_synonyms": ["bahari", "laut"],
    }
    mock_search.return_value = {
        "query": "pantai bali bahari laut",
        "model": "bm25",
        "latency_ms": 12.0,
        "total_hits": 2,
        "results": [],
    }
    response = client.get("/api/search?q=pantai+bali&model=bm25&expand=true")
    assert response.status_code == 200
    data = response.json()
    assert data["total_hits"] == 2
    mock_expand.assert_called_once_with("pantai bali")
    # The expanded query text should be forwarded to the search engine.
    assert mock_search.call_args.args[1] == "pantai bali bahari laut"


@patch("backend.app.api.routes.get_es_client")
@patch("backend.app.api.routes.search_documents")
def test_search_endpoint_dual_model(mock_search, mock_get_es):
    mock_get_es.return_value = MagicMock()
    mock_search.side_effect = [
        {
            "query": "pantai bali",
            "model": "bm25",
            "latency_ms": 10.0,
            "total_hits": 2,
            "results": [{"rank": 1, "score": 9.0, "title": "Pantai A"}],
        },
        {
            "query": "pantai bali",
            "model": "lm_dirichlet",
            "latency_ms": 11.0,
            "total_hits": 1,
            "results": [{"rank": 1, "score": 8.0, "title": "Pantai B"}],
        },
    ]
    response = client.get("/api/search?q=pantai+bali&model=both")
    assert response.status_code == 200
    data = response.json()
    assert data["model"] == "both"
    assert "bm25" in data["results"]
    assert "lm_dirichlet" in data["results"]
    assert data["results"]["bm25"]["total_hits"] == 2
    assert data["results"]["lm_dirichlet"]["total_hits"] == 1
    assert mock_search.call_count == 2


@patch("backend.app.api.routes.get_es_client")
@patch("backend.app.api.routes.compute_rocchio_query")
def test_rocchio_feedback_endpoint(mock_compute_rocchio, mock_get_es):
    mock_get_es.return_value = MagicMock()
    mock_get_es.return_value.search.return_value = {
        "hits": {"hits": []}
    }
    mock_compute_rocchio.return_value = {
        "original_query": "pantai bali",
        "weights": {"pantai": 1.0, "bali": 0.8},
        "elasticsearch_query": {
            "index": "wisata_custom",
            "body": {"query": {"bool": {}}, "size": 10},
        },
    }
    response = client.post(
        "/api/feedback/rocchio",
        json={
            "query": "pantai bali",
            "relevant_doc_ids": ["doc_1"],
            "non_relevant_doc_ids": [],
            "alpha": 1.0,
            "beta": 0.75,
            "gamma": 0.15,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["original_query"] == "pantai bali"
    assert data["weights"] == {"pantai": 1.0, "bali": 0.8}
    mock_compute_rocchio.assert_called_once()


class FakeObjectApiResponse:
    """Minimal stand-in for elasticsearch-py 8.x/9.x ObjectApiResponse."""

    def __init__(self, body):
        self.body = body

    def get(self, key, default=None):
        return self.body.get(key, default)

    def __getitem__(self, key):
        return self.body[key]


@patch("backend.app.api.routes.get_es_client")
@patch("backend.app.api.routes.compute_rocchio_query")
def test_rocchio_feedback_reads_object_api_response(mock_compute_rocchio, mock_get_es):
    """Regression: ObjectApiResponse is not a dict, so Rocchio hits must survive."""
    payload = {
        "hits": {
            "total": {"value": 1, "relation": "eq"},
            "hits": [
                {
                    "_id": "doc_pantai_kuta",
                    "_score": 4.2,
                    "_source": {
                        "doc_id": "doc_pantai_kuta",
                        "title": "Pantai Kuta",
                        "content": "Pasir putih di Bali dengan ombak yang ramah.",
                        "url": "https://example.com/kuta",
                        "source": "nativeindonesia",
                        "location": "Bali",
                        "category": "Wisata Bahari",
                    },
                }
            ],
        }
    }
    mock_get_es.return_value = MagicMock()
    mock_get_es.return_value.search.return_value = FakeObjectApiResponse(payload)
    mock_compute_rocchio.return_value = {
        "original_query": "pantai bali",
        "weights": {"pantai": 1.0},
        "elasticsearch_query": {
            "index": "wisata_custom",
            "body": {"query": {"bool": {}}, "size": 10},
        },
    }

    response = client.post(
        "/api/feedback/rocchio",
        json={"query": "pantai bali", "relevant_doc_ids": ["doc_pantai_kuta"]},
    )

    assert response.status_code == 200
    results = response.json()["results"]
    assert len(results) == 1
    assert results[0]["doc_id"] == "doc_pantai_kuta"
    assert results[0]["title"] == "Pantai Kuta"
    assert results[0]["rank"] == 1


@patch("backend.app.api.routes.inspect_preprocessing")
def test_inspect_preprocessing_endpoint(mock_inspect):
    mock_inspect.return_value = {
        "raw": "Pantai Kuta",
        "case_folded": "pantai kuta",
        "cleaned": "pantai kuta",
        "tokens": ["pantai", "kuta"],
        "filtered": ["pantai", "kuta"],
        "stemmed": ["pantai", "kuta"],
    }
    response = client.get("/api/inspect/preprocessing?text=Pantai+Kuta")
    assert response.status_code == 200
    data = response.json()
    assert data["tokens"] == ["pantai", "kuta"]
    assert data["stemmed"] == ["pantai", "kuta"]
    mock_inspect.assert_called_once_with("Pantai Kuta")


@patch("backend.app.api.routes.inspect_preprocessing")
def test_inspect_preprocessing_endpoint_uses_q_param(mock_inspect):
    mock_inspect.return_value = {
        "raw": "curug cipendok",
        "case_folded": "curug cipendok",
        "cleaned": "curug cipendok",
        "tokens": ["curug", "cipendok"],
        "filtered": ["curug", "cipendok"],
        "stemmed": ["curug", "cipendok"],
    }
    response = client.get("/api/inspect/preprocessing?q=curug+cipendok")
    assert response.status_code == 200
    mock_inspect.assert_called_once_with("curug cipendok")


@patch("backend.app.api.routes.get_es_client")
@patch("backend.app.api.routes.get_posting_list")
def test_inspect_posting_list_endpoint(mock_get_posting_list, mock_get_es):
    mock_get_es.return_value = MagicMock()
    mock_get_posting_list.return_value = {
        "index": "wisata_custom",
        "field": "content_preprocessed",
        "term": "pantai",
        "df": 3,
        "tf": 5,
        "postings": [{"doc_id": "doc_1", "term_freq": 2}],
    }
    response = client.get("/api/inspect/posting-list?term=pantai&index=wisata_custom")
    assert response.status_code == 200
    data = response.json()
    assert data["term"] == "pantai"
    assert data["df"] == 3
    assert data["tf"] == 5
    assert data["index"] == "wisata_custom"


def test_evaluation_endpoint():
    response = client.get("/api/evaluation")
    assert response.status_code == 200
    data = response.json()
    assert "available" in data
    assert "benchmarks" in data


class _FakeInfoClient:
    """Fake elasticsearch client whose info() can be scripted per test."""

    def __init__(self, info_result=None, info_error=None):
        self._info_result = info_result
        self._info_error = info_error

    def info(self):
        if self._info_error is not None:
            raise self._info_error
        return self._info_result


def test_startup_guard_flags_header_incompatibility():
    """A 9.x client against an 8.x server fails with the media-type error."""
    from backend.app.main import elasticsearch_client_mismatch

    error = Exception(
        "BadRequestError(400, 'media_type_header_exception', "
        "'Invalid media-type value on headers [Accept, Content-Type]', "
        "Accept version must be either version 8 or 7, but found 9. "
        "Accept=application/vnd.elasticsearch+json; compatible-with=9)"
    )
    message = elasticsearch_client_mismatch(
        client_factory=lambda: _FakeInfoClient(info_error=error)
    )
    assert message is not None
    assert "virtualenv" in message


def test_startup_guard_flags_major_version_mismatch():
    from backend.app.main import elasticsearch_client_mismatch

    message = elasticsearch_client_mismatch(
        client_factory=lambda: _FakeInfoClient(
            info_result={"version": {"number": "8.13.4"}}
        ),
        client_version=(9, 0, 0),
    )
    assert message is not None
    assert "8.13.4" in message


def test_startup_guard_passes_on_matching_versions():
    from backend.app.main import elasticsearch_client_mismatch

    message = elasticsearch_client_mismatch(
        client_factory=lambda: _FakeInfoClient(
            info_result={"version": {"number": "8.13.4"}}
        ),
        client_version=(8, 19, 3),
    )
    assert message is None


def test_startup_guard_fails_open_when_cluster_unreachable():
    from backend.app.main import elasticsearch_client_mismatch

    message = elasticsearch_client_mismatch(
        client_factory=lambda: _FakeInfoClient(
            info_error=ConnectionError("connection refused")
        )
    )
    assert message is None
