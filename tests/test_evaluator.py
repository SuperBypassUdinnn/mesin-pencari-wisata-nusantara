"""Unit tests for the IR evaluation engine."""

import json
from unittest.mock import MagicMock

from backend.app.engine.evaluator import (
    compute_average_precision,
    compute_f1,
    compute_precision_at_k,
    compute_recall,
    evaluate_retrieval_run,
    load_qrels,
    load_queries,
    run_full_evaluation,
)


def test_metric_calculations():
    retrieved = [
        "doc_1",
        "doc_2",
        "doc_3",
        "doc_4",
        "doc_5",
        "doc_6",
        "doc_7",
        "doc_8",
        "doc_9",
        "doc_10",
    ]
    relevant = {"doc_1", "doc_3", "doc_5", "doc_12", "doc_15"}

    p10 = compute_precision_at_k(retrieved, relevant, k=10)
    assert p10 == 0.3

    rec = compute_recall(retrieved, relevant)
    assert rec == 0.6

    f1 = compute_f1(p10, rec)
    assert round(f1, 4) == 0.4000

    ap = compute_average_precision(retrieved, relevant)
    # Positions: 1 (1/1), 3 (2/3), 5 (3/5) -> (1.0 + 0.6667 + 0.6) / 5 = 0.4533
    assert 0.45 < ap < 0.46

    summary = evaluate_retrieval_run(retrieved, relevant, k=10)
    assert summary["precision_at_10"] == 0.3
    assert summary["recall"] == 0.6
    assert round(summary["f1"], 4) == 0.4000
    assert 0.45 < summary["ap"] < 0.46


def test_metric_edge_cases():
    assert compute_precision_at_k([], {"doc_1"}, k=10) == 0.0
    assert compute_precision_at_k(["doc_1"], {"doc_1"}, k=0) == 0.0
    assert compute_recall(["doc_1"], set()) == 0.0
    assert compute_f1(0.0, 0.0) == 0.0
    assert compute_average_precision(["doc_1", "doc_1"], {"doc_1"}) == 1.0
    assert compute_average_precision([], {"doc_1"}) == 0.0


def test_load_queries_and_qrels(tmp_path):
    queries_file = tmp_path / "queries.json"
    queries_file.write_text(
        json.dumps(
            [
                {
                    "query_id": "Q01",
                    "query": "pantai bali",
                    "category": "Wisata Bahari",
                },
                {
                    "query_id": "Q02",
                    "query": "candi jogja",
                    "category": "Wisata Sejarah",
                },
            ]
        ),
        encoding="utf-8",
    )

    qrels_file = tmp_path / "qrels.csv"
    qrels_file.write_text(
        "query_id,doc_id,relevance\n"
        "Q01,wisata_001,1\n"
        "Q01,wisata_002,0\n"
        "Q02,wisata_010,1\n",
        encoding="utf-8",
    )

    queries = load_queries(queries_file)
    qrels = load_qrels(qrels_file)

    assert len(queries) == 2
    assert queries[0]["query_id"] == "Q01"
    assert qrels == {"Q01": {"wisata_001"}, "Q02": {"wisata_010"}}


def test_run_full_evaluation_compiles_benchmarks_and_per_query(tmp_path):
    queries_file = tmp_path / "queries.json"
    queries_file.write_text(
        json.dumps(
            [
                {
                    "query_id": "Q01",
                    "query": "pantai bali",
                    "category": "Wisata Bahari",
                }
            ]
        ),
        encoding="utf-8",
    )
    qrels_file = tmp_path / "qrels.csv"
    qrels_file.write_text(
        "query_id,doc_id,relevance\nQ01,wisata_001,1\nQ01,wisata_002,1\n",
        encoding="utf-8",
    )
    output_file = tmp_path / "evaluation_results.json"

    def fake_search(index, body):
        fields = body["query"]["multi_match"]["fields"]
        if index == "wisata_custom" and "content_preprocessed.lm" in fields:
            ids = ["wisata_002", "wisata_001", "wisata_099"]
        elif index == "wisata_custom":
            ids = ["wisata_001", "wisata_099", "wisata_002"]
        else:
            ids = ["wisata_099", "wisata_001", "wisata_098"]
        hits = [
            {"_id": doc_id, "_score": 5.0 - idx, "_source": {"title": doc_id}}
            for idx, doc_id in enumerate(ids)
        ]
        return {
            "hits": {
                "total": {"value": len(ids), "relation": "eq"},
                "hits": hits,
            }
        }

    mock_es = MagicMock()
    mock_es.search.side_effect = fake_search

    report = run_full_evaluation(
        mock_es,
        queries_path=queries_file,
        qrels_path=qrels_file,
        output_path=output_file,
        top_k=10,
    )

    assert output_file.exists()
    assert report["num_queries"] == 1
    by_model = {row["model"]: row for row in report["benchmarks"]}
    assert set(by_model) == {"bm25", "lm_dirichlet", "baseline"}
    assert (
        by_model["lm_dirichlet"]["map"]
        > by_model["bm25"]["map"]
        > by_model["baseline"]["map"]
    )
    assert len(report["per_query"]) == 1
    assert report["per_query"][0]["relevant_docs"] == 2
    assert set(report["per_query"][0]["models"]) == {
        "bm25",
        "lm_dirichlet",
        "baseline",
    }
