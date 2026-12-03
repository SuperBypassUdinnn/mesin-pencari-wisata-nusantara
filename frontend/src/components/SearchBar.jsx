import { Search, SlidersHorizontal } from 'lucide-react'

export default function SearchBar({ query, onQueryChange, model, onModelChange, topK, onTopKChange, expand, onExpandChange, onSearch, busy, onOpenInspector }) {
  return (
    <section className="search-controls" aria-label="Kontrol pencarian wisata">
      <form onSubmit={onSearch} role="search" className="search-form">
        <label htmlFor="tourism-query" className="sr-only">Kata kunci wisata</label>
        <input
          id="tourism-query"
          type="search"
          className="search-input"
          placeholder="Contoh: pantai pasir putih Bali"
          value={query}
          onChange={(event) => onQueryChange(event.target.value)}
        />
        <button type="submit" className="btn btn-primary search-button" disabled={busy || !query.trim()}>
          <Search size={17} aria-hidden="true" />
          {busy ? 'Searching...' : 'Search'}
        </button>
      </form>

      <div className="control-grid">
        <div className="control-field">
          <label htmlFor="retrieval-model">Retrieval Model</label>
          <select id="retrieval-model" className="select-input" value={model} onChange={(event) => onModelChange(event.target.value)}>
            <option value="bm25">BM25 Custom</option>
            <option value="lm_dirichlet">LM Dirichlet Custom</option>
            <option value="baseline">Standard Baseline</option>
            <option value="both">Compare BM25 vs LM Dirichlet</option>
          </select>
        </div>
        <div className="control-field">
          <label htmlFor="result-count">Results</label>
          <select id="result-count" className="select-input" value={topK} onChange={(event) => onTopKChange(Number(event.target.value))}>
            <option value={10}>10 results</option>
            <option value={20}>20 results</option>
          </select>
        </div>
      </div>
      <div className="control-bottom">
        <label className="checkbox-control">
          <input type="checkbox" checked={expand} onChange={(event) => onExpandChange(event.target.checked)} />
          <span>Synonym expansion</span>
        </label>
        <button type="button" className="btn btn-soft inspector-trigger" onClick={onOpenInspector}>
          <SlidersHorizontal size={15} aria-hidden="true" /> Inspection Tools
        </button>
      </div>
    </section>
  )
}