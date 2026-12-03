# WisataNusantara Frontend

React 18 + Vite + Tailwind CSS v4 frontend for Kelompok 10, Praktikum Penelusuran Informasi.

## User interface

- `/`: ranked tourism article search with BM25, LM Dirichlet, Standard baseline, dual-model split view, query expansion, relevance feedback, and inspection modal.
- `/evaluation`: real evaluation benchmarks, grouped bar chart, radar chart, per-model metrics, and per-query results.
- Inspection modal: backend-driven preprocessing stages and posting lists.

## Local development

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000`. The Vite proxy forwards `/api/*` to `http://127.0.0.1:8000`.

Start FastAPI and Elasticsearch from the repository root, following the root README. Frontend requests are never filled with hard-coded search results or made-up evaluation metrics.

## Checks

```bash
npm run lint
npm run build
```

Run backend tests and repository quality gates from the repository root according to `docs/TEAM_WORKFLOW.md`.

## API dependency notes

The frontend uses the existing FastAPI endpoints:

- `GET /api/search`: `q`, `model` (`bm25`, `lm_dirichlet`, `baseline`, `both`), `expand`, `top_k`.
- `POST /api/feedback/rocchio`: query and relevant/non-relevant document ID arrays.
- `GET /api/inspect/preprocessing`: `text`.
- `GET /api/inspect/posting-list`: `term`, `index`.
- `GET /api/evaluation`: benchmarks from the evaluation module.

**Backend blocker:** `format_search_hit()` currently does not expose Elasticsearch `_id`. Member 2 must include `doc_id` in each result for Rocchio controls to be enabled. This frontend intentionally disables those controls without an ID.

**Evaluation integration:** The dashboard displays only real data. Model benchmarks may be an array or object with model names and keys such as `precision_at_10`, `recall`, `f1`, and `map`. Per-query analysis is shown when per-query AP entries are available. Member 4 must confirm the final JSON format; modify the frontend normalizer if necessary.

**Comparison correctness:** Member 2 must verify that BM25 and LM Dirichlet use distinct similarity settings. The frontend does not implement retrieval scoring.
