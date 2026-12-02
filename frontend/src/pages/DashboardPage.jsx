import { useEffect, useMemo, useState } from 'react'
import { RefreshCw } from 'lucide-react'
import EvaluationCharts from '../components/EvaluationCharts.jsx'
import { api } from '../services/api.js'

const MODEL_NAMES = {
  bm25: 'BM25 Custom',
  lm_dirichlet: 'LM Dirichlet Custom',
  baseline: 'Standard Baseline',
}
const METRIC_NAMES = [
  ['Precision@10', 'precision_at_10'],
  ['Recall', 'recall'],
  ['F1-Score', 'f1'],
  ['MAP', 'map'],
]

function asNumber(value) {
  if (value === null || value === undefined || value === '') return null
  const number = Number(value)
  return Number.isFinite(number) ? number : null
}

function findMetric(item, keys) {
  if (!item || typeof item !== 'object') return null
  const nested = [item.metrics, item.aggregate, item.scores].filter((part) => part && typeof part === 'object')
  for (const source of [item, ...nested]) {
    for (const key of keys) {
      const number = asNumber(source[key])
      if (number !== null) return number
    }
  }
  return null
}

function modelId(name) {
  const label = String(name || '').toLowerCase()
  if (label.includes('dirichlet') || label === 'lm') return 'lm_dirichlet'
  if (label.includes('baseline') || label.includes('standard')) return 'baseline'
  if (label.includes('bm25')) return 'bm25'
  return label
}

function modelsFromResponse(payload) {
  let raw = payload?.benchmarks ?? payload?.models ?? payload?.summary?.models ?? payload?.summary ?? null
  if (raw && !Array.isArray(raw) && typeof raw === 'object') {
    raw = Object.entries(raw).map(([name, metrics]) => ({
      model: name,
      ...(metrics && typeof metrics === 'object' ? metrics : {}),
    }))
  }
  if (!Array.isArray(raw)) return []

  return raw.filter((row) => row && typeof row === 'object').map((row, index) => {
    const rawName = row.model || row.configuration || row.method || row.name || `Model ${index + 1}`
    const id = modelId(rawName)
    return {
      id,
      name: MODEL_NAMES[id] || String(rawName),
      precision_at_10: findMetric(row, ['precision_at_10', 'precision@10', 'precision_at10', 'p_at_10', 'p10', 'P@10']),
      recall: findMetric(row, ['recall', 'Recall']),
      f1: findMetric(row, ['f1', 'f1_score', 'f1Score', 'F1', 'f1-score']),
      map: findMetric(row, ['map', 'MAP', 'mean_average_precision']),
      latency_ms: findMetric(row, ['latency_ms', 'avg_latency_ms', 'average_latency_ms']),
    }
  })
}

function queriesFromResponse(payload) {
  const raw = payload?.per_query ?? payload?.queries ?? payload?.query_results
  if (Array.isArray(raw)) return raw
  if (raw && typeof raw === 'object') return Object.entries(raw).map(([query, details]) => ({ query, ...(details && typeof details === 'object' ? details : {}) }))
  return []
}

function perQueryAP(item, model) {
  const aliases = model === 'bm25'
    ? ['bm25', 'bm25_custom']
    : model === 'lm_dirichlet'
      ? ['lm_dirichlet', 'lm_dirichlet_custom', 'lm']
      : ['baseline', 'standard_baseline']
  for (const alias of aliases) {
    const source = item?.models?.[alias] ?? item?.results?.[alias] ?? item?.[alias]
    const value = findMetric(source, ['ap', 'AP', 'average_precision'])
    if (value !== null) return value
    const direct = findMetric(item, [`${alias}_ap`, `${alias}_average_precision`])
    if (direct !== null) return direct
  }
  return null
}

function fmt(value) {
  return typeof value === 'number' && Number.isFinite(value) ? value.toFixed(3) : '—'
}

export default function DashboardPage() {
  const [payload, setPayload] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    api.evaluation(controller.signal).then((data) => {
      setPayload(data)
      setError('')
    }).catch((err) => {
      if (err.name !== 'AbortError') setError(err.message)
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false)
    })
    return () => controller.abort()
  }, [refresh])

  const models = useMemo(() => modelsFromResponse(payload), [payload])
  const queries = useMemo(() => queriesFromResponse(payload), [payload])
  const chartReady = ['bm25', 'lm_dirichlet', 'baseline'].every((id) => {
    const row = models.find((item) => item.id === id)
    return row && METRIC_NAMES.every(([, metric]) => row[metric] !== null && row[metric] >= 0 && row[metric] <= 1)
  })
  const hasBenchmarks = payload?.available !== false && models.length > 0

  function reload() {
    setLoading(true)
    setError('')
    setRefresh((value) => value + 1)
  }

  return (
    <div className="page dashboard-page">
      <header className="dashboard-heading">
        <div><h1>Evaluation Dashboard</h1><p>BM25 Custom vs LM Dirichlet Custom vs Standard Baseline</p></div>
        <div className="dashboard-actions">
          {queries.length > 0 && <span className="soft-chip">{queries.length} Test Queries</span>}
          <button type="button" className="btn btn-soft" disabled={loading} onClick={reload}><RefreshCw size={15} aria-hidden="true"/> Refresh</button>
        </div>
      </header>

      {loading && <div className="panel message" role="status">Loading evaluation data...</div>}
      {error && <div className="message error-message" role="alert">{error}</div>}
      {!loading && !error && !hasBenchmarks && <div className="panel empty-state"><h2>Evaluation data unavailable</h2><p>The backend must provide <code>data/ground_truth/evaluation_results.json</code> through <code>GET /api/evaluation</code>. The dashboard never substitutes sample scores for real evaluation results.</p></div>}

      {!loading && !error && hasBenchmarks && <>
        <div className="metric-grid">
          {METRIC_NAMES.map(([label, metric]) => {
            const sorted = models.filter((row) => typeof row[metric] === 'number').sort((a, b) => b[metric] - a[metric])
            const best = sorted[0]
            return <section key={metric} className="panel metric-card"><span>{label}</span><strong>{fmt(best?.[metric])}</strong><small>{best ? `Best: ${best.name}` : 'Metric unavailable'}</small></section>
          })}
        </div>

        {chartReady ? <EvaluationCharts models={models} /> : <div className="message warning-message">Some model metrics are incomplete or outside 0–1. The comparison charts will appear when BM25, LM Dirichlet, and Baseline all have valid P@10, Recall, F1, and MAP values.</div>}

        <section className="table-section">
          <h2>Tabel Evaluasi Model</h2>
          <div className="panel table-scroll"><table className="data-table"><thead><tr><th>Model Configuration</th>{METRIC_NAMES.map(([label]) => <th key={label}>{label}</th>)}<th>Avg Latency</th></tr></thead><tbody>{models.map((row, index) => <tr key={`${row.name}-${index}`}><td className={row.id === 'bm25' ? 'accent' : ''}>{row.name}</td>{METRIC_NAMES.map(([, key]) => <td key={key} className="mono">{fmt(row[key])}</td>)}<td className="mono">{row.latency_ms === null ? '—' : `${fmt(row.latency_ms)} ms`}</td></tr>)}</tbody></table></div>
        </section>

        <section className="table-section">
          <div className="section-title-row"><h2>Per-Query Analysis</h2><p>Average Precision (AP) breakdown per test query</p></div>
          {queries.length ? <div className="panel table-scroll"><table className="data-table"><thead><tr><th>Query Uji</th><th>Rel Docs</th><th>BM25 AP</th><th>LM Dirichlet AP</th><th>Baseline AP</th></tr></thead><tbody>{queries.map((item, index) => <tr key={`${item.query || item.query_id || index}-${index}`}><td>{item.query || item.query_text || item.query_id || `Query ${index + 1}`}</td><td>{item.relevant_docs ?? item.rel_docs ?? '—'}</td><td className="mono">{fmt(perQueryAP(item, 'bm25'))}</td><td className="mono">{fmt(perQueryAP(item, 'lm_dirichlet'))}</td><td className="mono">{fmt(perQueryAP(item, 'baseline'))}</td></tr>)}</tbody></table></div> : <div className="panel empty-state">Rincian per-query belum dikirim dalam respons evaluasi.</div>}
        </section>
      </>}
    </div>
  )
}