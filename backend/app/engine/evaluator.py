"""Automated IR evaluation engine for mesin-pencari-wisata-nusantara.

Evaluates ranked retrieval runs across three Elasticsearch configurations:
- bm25: Okapi BM25 on wisata_custom
- lm_dirichlet: Language Model with Dirichlet smoothing on wisata_custom
- baseline: Standard BM25 on wisata_baseline

Computes Precision@10, Recall, F1-Score, and Mean Average Precision (MAP)
against ground truth queries (queries.json) and binary relevance judgments
(qrels.csv), writing the benchmark report to evaluation_results.json.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set

from elasticsearch import Elasticsearch

from backend.app.engine.searcher import (
    INDEX_BASELINE,
    INDEX_CUSTOM,
    MODEL_BASELINE,
    MODEL_BM25,
    MODEL_LM_DIRICHLET,
    search_documents,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_GROUND_TRUTH_DIR = REPO_ROOT / "data" / "ground_truth"
DEFAULT_QUERIES_PATH = DEFAULT_GROUND_TRUTH_DIR / "queries.json"
DEFAULT_QRELS_PATH = DEFAULT_GROUND_TRUTH_DIR / "qrels.csv"
DEFAULT_OUTPUT_PATH = DEFAULT_GROUND_TRUTH_DIR / "evaluation_results.json"
DEFAULT_ES_URL = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200")

EVALUATION_MODELS = (MODEL_BM25, MODEL_LM_DIRICHLET, MODEL_BASELINE)
MODEL_LABELS = {
    MODEL_BM25: "BM25 Custom",
    MODEL_LM_DIRICHLET: "LM Dirichlet Custom",
    MODEL_BASELINE: "Standard Baseline",
}
MODEL_INDEXES = {
    MODEL_BM25: INDEX_CUSTOM,
    MODEL_LM_DIRICHLET: INDEX_CUSTOM,
    MODEL_BASELINE: INDEX_BASELINE,
}


def compute_precision_at_k(
    retrieved: Sequence[str],
    relevant: Set[str],
    k: int = 10,
) -> float:
    """Compute Precision@K as |retrieved[:k] & relevant| / k."""
    if k <= 0 or not retrieved:
        return 0.0
    top_k = retrieved[:k]
    hits = sum(1 for doc_id in dict.fromkeys(top_k) if doc_id in relevant)
    return hits / float(k)


def compute_recall(retrieved: Sequence[str], relevant: Set[str]) -> float:
    """Compute Recall as |retrieved & relevant| / |relevant|."""
    if not relevant or not retrieved:
        return 0.0
    hits = len(set(retrieved) & relevant)
    return hits / float(len(relevant))


def compute_f1(precision: float, recall: float) -> float:
    """Compute harmonic mean (F1-Score) of precision and recall."""
    if precision + recall <= 0.0:
        return 0.0
    return 2.0 * precision * recall / (precision + recall)


def compute_average_precision(
    retrieved: Sequence[str],
    relevant: Set[str],
) -> float:
    """Compute Average Precision (AP) over a ranked list of document IDs."""
    if not relevant or not retrieved:
        return 0.0

    seen: Set[str] = set()
    relevant_hits = 0
    precision_sum = 0.0

    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in seen:
            continue
        seen.add(doc_id)
        if doc_id in relevant:
            relevant_hits += 1
            precision_sum += relevant_hits / float(rank)

    return precision_sum / float(len(relevant))


def evaluate_retrieval_run(
    retrieved: Sequence[str],
    relevant: Set[str],
    k: int = 10,
) -> Dict[str, float]:
    """Compute P@K, Recall, F1, and AP for a single query ranking."""
    precision = compute_precision_at_k(retrieved, relevant, k=k)
    recall = compute_recall(retrieved, relevant)
    f1 = compute_f1(precision, recall)
    ap = compute_average_precision(retrieved, relevant)
    return {
        f"precision_at_{k}": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "ap": round(ap, 6),
    }


def load_queries(
    queries_path: Path | str = DEFAULT_QUERIES_PATH,
) -> List[Dict[str, Any]]:
    """Load evaluation queries from JSON."""
    path = Path(queries_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("queries", [])
    if not isinstance(payload, list):
        raise ValueError(f"Expected list of queries in {path}")
    return [dict(item) for item in payload]


def load_qrels(qrels_path: Path | str = DEFAULT_QRELS_PATH) -> Dict[str, Set[str]]:
    """Load binary relevance judgments from CSV into {query_id: {doc_id, ...}}."""
    path = Path(qrels_path)
    qrels: Dict[str, Set[str]] = {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            query_id = str(row.get("query_id", "")).strip()
            doc_id = str(row.get("doc_id", "")).strip()
            if not query_id or not doc_id:
                continue
            qrels.setdefault(query_id, set())
            try:
                rel = int(str(row.get("relevance", "0")).strip())
            except ValueError:
                rel = 0
            if rel > 0:
                qrels[query_id].add(doc_id)
    return qrels


def run_full_evaluation(
    es_client,
    queries_path: Path | str = DEFAULT_QUERIES_PATH,
    qrels_path: Path | str = DEFAULT_QRELS_PATH,
    output_path: Optional[Path | str] = DEFAULT_OUTPUT_PATH,
    top_k: int = 20,
    k_precision: int = 10,
) -> Dict[str, Any]:
    """Run all ground truth queries across the three models and save metrics."""
    queries = load_queries(queries_path)
    qrels = load_qrels(qrels_path)

    per_query: List[Dict[str, Any]] = []
    aggregates: Dict[str, List[Dict[str, float]]] = {
        model: [] for model in EVALUATION_MODELS
    }

    for entry in queries:
        query_id = str(entry.get("query_id", "")).strip()
        query_text = str(entry.get("query", "")).strip()
        category = str(entry.get("category", "")).strip()
        relevant = qrels.get(query_id, set())

        model_scores: Dict[str, Dict[str, Any]] = {}
        for model in EVALUATION_MODELS:
            response = search_documents(
                es_client,
                query=query_text,
                model=model,
                top_k=top_k,
            )
            retrieved = [
                str(item.get("doc_id", "")).strip()
                for item in response.get("results", [])
                if item.get("doc_id")
            ]
            metrics = evaluate_retrieval_run(retrieved, relevant, k=k_precision)
            latency_ms = float(response.get("latency_ms", 0.0) or 0.0)
            metrics["latency_ms"] = round(latency_ms, 4)
            model_scores[model] = metrics
            if relevant:
                aggregates[model].append(metrics)

        per_query.append(
            {
                "query_id": query_id,
                "query": query_text,
                "category": category,
                "relevant_docs": len(relevant),
                "models": model_scores,
            }
        )

    p_key = f"precision_at_{k_precision}"
    benchmarks: List[Dict[str, Any]] = []
    for model in EVALUATION_MODELS:
        rows = aggregates[model]
        count = len(rows)
        if count > 0:
            mean_p = sum(item[p_key] for item in rows) / count
            mean_r = sum(item["recall"] for item in rows) / count
            mean_f1 = sum(item["f1"] for item in rows) / count
            mean_ap = sum(item["ap"] for item in rows) / count
            mean_latency = sum(item["latency_ms"] for item in rows) / count
        else:
            mean_p = mean_r = mean_f1 = mean_ap = mean_latency = 0.0

        benchmarks.append(
            {
                "model": model,
                "label": MODEL_LABELS[model],
                "index": MODEL_INDEXES[model],
                p_key: round(mean_p, 6),
                "recall": round(mean_r, 6),
                "f1": round(mean_f1, 6),
                "map": round(mean_ap, 6),
                "avg_latency_ms": round(mean_latency, 4),
            }
        )

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "num_queries": len(queries),
        "top_k": top_k,
        "precision_k": k_precision,
        "benchmarks": benchmarks,
        "per_query": per_query,
    }

    if output_path is not None:
        out_path = Path(output_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    return report


def main(es_url: str = DEFAULT_ES_URL, top_k: int = 20) -> int:
    """CLI entrypoint to evaluate live Elasticsearch indexes."""
    es_client = Elasticsearch(es_url)
    if not es_client.ping():
        print(f"Error: Unable to connect to Elasticsearch at {es_url}")
        return 1

    report = run_full_evaluation(es_client, top_k=top_k)
    print(f"Evaluated {report['num_queries']} queries -> {DEFAULT_OUTPUT_PATH}")
    for row in report["benchmarks"]:
        print(
            f"  {row['label']}: P@10={row['precision_at_10']:.4f} "
            f"Recall={row['recall']:.4f} F1={row['f1']:.4f} "
            f"MAP={row['map']:.4f} Latency={row['avg_latency_ms']:.2f}ms"
        )
    return 0


if __name__ == "__main__":
    target_url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ES_URL
    sys.exit(main(target_url))
