import ResultCard from './ResultCard.jsx'

const MODEL_PANELS = [
  { key: 'bm25', title: 'BM25 Custom', label: 'Probabilistic ranking' },
  { key: 'lm_dirichlet', title: 'LM Dirichlet Custom', label: 'Language model ranking' },
]

export default function SplitView({ results }) {
  return (
    <div className="split-view">
      {MODEL_PANELS.map(({ key, title, label }) => {
        const payload = results?.[key]
        const items = Array.isArray(payload?.results) ? payload.results : []
        return (
          <section className="split-column" key={key} aria-label={`Results for ${title}`}>
            <header className="split-header">
              <h2>{title}</h2>
              <p>{label}</p>
              <span>{payload?.total_hits ?? payload?.total ?? items.length} matches · {typeof payload?.latency_ms === 'number' ? `${Math.round(payload.latency_ms)} ms` : '— ms'}</span>
            </header>
            <div className="split-results">
              {items.length ? items.map((item, index) => <ResultCard key={`${item.url || item.title || key}-${index}`} result={item} compact />) : <p className="empty-inline">Tidak ditemukan hasil untuk model ini.</p>}
            </div>
          </section>
        )
      })}
      <p className="split-note">Skor BM25 dan LM Dirichlet memiliki skala berbeda. Bandingkan urutan dokumen dan metrik evaluasi, bukan besarnya skor mentah.</p>
    </div>
  )
}