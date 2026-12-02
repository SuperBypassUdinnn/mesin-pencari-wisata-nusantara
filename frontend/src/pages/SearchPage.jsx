import { useEffect, useRef, useState } from 'react'
import { RotateCcw } from 'lucide-react'
import SearchBar from '../components/SearchBar.jsx'
import ResultCard from '../components/ResultCard.jsx'
import SplitView from '../components/SplitView.jsx'
import InspectorModal from '../components/InspectorModal.jsx'
import { api } from '../services/api.js'

function countFeedback(feedback) {
  return Object.values(feedback).filter(Boolean).length
}

export default function SearchPage() {
  const [query, setQuery] = useState('pantai pasir putih Bali')
  const [model, setModel] = useState('bm25')
  const [topK, setTopK] = useState(10)
  const [expand, setExpand] = useState(false)
  const [response, setResponse] = useState(null)
  const [submittedQuery, setSubmittedQuery] = useState('')
  const [submittedModel, setSubmittedModel] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [inspectorOpen, setInspectorOpen] = useState(false)
  const [feedback, setFeedback] = useState({})
  const [refinedResponse, setRefinedResponse] = useState(null)
  const [refining, setRefining] = useState(false)
  const [feedbackError, setFeedbackError] = useState('')
  const pending = useRef(null)

  useEffect(() => () => pending.current?.abort(), [])

  async function handleSearch(event) {
    event.preventDefault()
    const text = query.trim()
    if (!text) return

    pending.current?.abort()
    const controller = new AbortController()
    pending.current = controller
    setBusy(true)
    setError('')
    setFeedbackError('')
    setFeedback({})
    setRefinedResponse(null)
    setResponse(null)
    setSubmittedModel(model)
    setSubmittedQuery(text)

    try {
      const payload = await api.search({ query: text, model, expand, topK, signal: controller.signal })
      if (!controller.signal.aborted) setResponse(payload)
    } catch (err) {
      if (err.name !== 'AbortError') setError(err.message)
    } finally {
      if (pending.current === controller) {
        setBusy(false)
        pending.current = null
      }
    }
  }

  function handleFeedback(docId, value) {
    setFeedback((previous) => ({ ...previous, [docId]: previous[docId] === value ? null : value }))
    setRefinedResponse(null)
    setFeedbackError('')
  }

  async function applyFeedback() {
    const relevantDocIds = Object.entries(feedback).filter(([, value]) => value === 'relevant').map(([id]) => id)
    const nonRelevantDocIds = Object.entries(feedback).filter(([, value]) => value === 'non_relevant').map(([id]) => id)
    if (!relevantDocIds.length && !nonRelevantDocIds.length) return

    setRefining(true)
    setFeedbackError('')
    try {
      const payload = await api.rocchio({ query: submittedQuery, relevantDocIds, nonRelevantDocIds })
      setRefinedResponse(payload)
    } catch (err) {
      setFeedbackError(err.message)
    } finally {
      setRefining(false)
    }
  }

  const isSplit = submittedModel === 'both'
  const singleResults = !isSplit && Array.isArray(response?.results) ? response.results : []
  const canRate = submittedModel === 'bm25' || submittedModel === 'lm_dirichlet'
  const missingIds = canRate && singleResults.length > 0 && singleResults.some((item) => !item.doc_id && !item.document_id)
  const marked = countFeedback(feedback)
  const total = response?.total_hits ?? response?.total ?? singleResults.length
  const latency = typeof response?.latency_ms === 'number' ? `${Math.round(response.latency_ms)} ms` : '— ms'
  const expanded = response?.expansion

  return (
    <div className="page search-page">
      <div className="page-heading">
        <h1>Explore Nusantara</h1>
        <p>Search Indonesian tourism articles.</p>
      </div>

      <SearchBar
        query={query} onQueryChange={setQuery}
        model={model} onModelChange={setModel}
        topK={topK} onTopKChange={setTopK}
        expand={expand} onExpandChange={setExpand}
        onSearch={handleSearch} busy={busy}
        onOpenInspector={() => setInspectorOpen(true)}
      />

      {expanded && <div className="expansion-banner">
        <strong>Query Expansion</strong>
        <div className="expansion-lines"><span>Before: {expanded.original || submittedQuery}</span><span>After: {expanded.expanded || submittedQuery}</span></div>
        {Array.isArray(expanded.added_synonyms) && expanded.added_synonyms.length > 0 && <div className="badge-row">{expanded.added_synonyms.map((word) => <span className="meta-badge meta-badge-1" key={word}>{word}</span>)}</div>}
        {!expanded.has_expansion && <p className="muted-small">No matching synonyms were added to this query.</p>}
      </div>}

      <div className="results-heading">
        <h2>Search Results</h2>
        {response && <span>{isSplit ? 'BM25 vs LM Dirichlet' : `${total} matches · ${latency}`}</span>}
      </div>

      {busy && <div className="panel message" role="status">Searching articles from the retrieval engine...</div>}
      {error && <div className="message error-message" role="alert">{error}</div>}
      {!busy && !error && !response && <div className="panel empty-state">Enter a query and click Search to view articles from the dataset.</div>}

      {!busy && response && (
        <>
          {isSplit ? <SplitView results={response.results} /> : <>
            <div className="result-list">
              {singleResults.length ? singleResults.map((item, index) => <ResultCard key={`${item.doc_id || item.url || item.title || 'article'}-${index}`} result={item} allowFeedback={canRate} feedbackValue={feedback[item.doc_id ?? item.document_id]} onFeedback={handleFeedback} />) : <div className="panel empty-state">Tidak ada artikel yang cocok. Coba kata kunci wisata lainnya.</div>}
            </div>

            {missingIds && <div className="message warning-message" role="status"><strong>Rocchio belum dapat diaktifkan.</strong> Backend perlu mengirim field <code>doc_id</code> pada setiap hasil pencarian. Tampilan dan pencarian lain tetap bisa digunakan.</div>}

            {canRate && marked > 0 && <div className="rocchio-banner">
              <div><strong>{marked} document(s) marked</strong><p>Rocchio: α = 1.0 · β = 0.75 · γ = 0.15</p></div>
              <button type="button" className="btn btn-primary" disabled={refining} onClick={applyFeedback}>{refining ? 'Applying...' : 'Apply Rocchio Feedback'}</button>
            </div>}

            {feedbackError && <div className="message error-message" role="alert">{feedbackError}</div>}

            {refinedResponse && <section className="refinement-section">
              <div className="results-heading"><h2>Re-ranked Results (Rocchio)</h2><button className="btn btn-soft" type="button" onClick={() => setRefinedResponse(null)}><RotateCcw size={15} aria-hidden="true" /> Hide feedback results</button></div>
              <p className="muted-small">Term weights generated by the backend from marked documents:</p>
              <div className="weight-list">{Object.entries(refinedResponse.weights || {}).filter(([, value]) => typeof value === 'number').sort((a, b) => b[1] - a[1]).slice(0, 12).map(([term, weight]) => <span className="weight-chip" key={term}>{term}: {weight.toFixed(3)}</span>)}</div>
              <div className="result-list">{Array.isArray(refinedResponse.results) && refinedResponse.results.length ? refinedResponse.results.map((item, index) => <ResultCard key={`${item.url || item.title || 'refined'}-${index}`} result={item} />) : <div className="panel empty-state">No re-ranked articles returned by the backend.</div>}</div>
            </section>}
          </>}
        </>
      )}

      {inspectorOpen && <InspectorModal onClose={() => setInspectorOpen(false)} />}
    </div>
  )
}