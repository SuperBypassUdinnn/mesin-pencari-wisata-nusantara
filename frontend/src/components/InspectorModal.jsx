import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { api } from '../services/api.js'

const PREPROCESSING_STAGES = [
  { label: '1. Teks asli', key: 'raw' },
  { label: '2. Case folding', key: 'case_folded' },
  { label: '3. Cleaning', key: 'cleaned' },
  { label: '4. Tokenization', key: 'tokens' },
  { label: '5. Stopword removal', key: 'filtered' },
  { label: '6. Sastrawi stemming', key: 'stemmed' },
]

function TokenList({ items, emphasis }) {
  return <div className="token-list">{items.length ? items.map((token, i) => <span className={`token${emphasis ? ' token-final' : ''}`} key={`${token}-${i}`}>{token}</span>) : <span className="muted-small">Tidak ada token.</span>}</div>
}

export default function InspectorModal({ onClose }) {
  const [tab, setTab] = useState('preprocessing')
  const [text, setText] = useState('Pantai pasir putih di Bali Selatan sangat memukau wisatawan!')
  const [term, setTerm] = useState('pantai')
  const [index, setIndex] = useState('wisata_custom')
  const [preprocessing, setPreprocessing] = useState(null)
  const [posting, setPosting] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    function onEscape(event) { if (event.key === 'Escape') onClose() }
    document.addEventListener('keydown', onEscape)
    return () => document.removeEventListener('keydown', onEscape)
  }, [onClose])

  function changeTab(next) { setTab(next); setError('') }

  async function handlePreprocessing(event) {
    event.preventDefault()
    if (!text.trim()) return
    setLoading(true); setError(''); setPreprocessing(null)
    try { setPreprocessing(await api.preprocessing(text.trim())) }
    catch (err) { setError(err.message) }
    finally { setLoading(false) }
  }

  async function handlePosting(event) {
    event.preventDefault()
    if (!term.trim()) return
    setLoading(true); setError(''); setPosting(null)
    try { setPosting(await api.postingList(term.trim(), index)) }
    catch (err) { setError(err.message) }
    finally { setLoading(false) }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
      <section className="inspector-dialog" role="dialog" aria-modal="true" aria-labelledby="inspector-title">
        <div className="modal-header">
          <div><h2 id="inspector-title">Inspection Tools</h2><p>Inspect text preprocessing stages and inverted index posting lists.</p></div>
          <button className="modal-x" type="button" aria-label="Tutup inspector" onClick={onClose}><X size={20} /></button>
        </div>
        <div className="modal-tabs" role="tablist" aria-label="Jenis inspeksi">
          <button type="button" role="tab" aria-selected={tab === 'preprocessing'} className={tab === 'preprocessing' ? 'selected' : ''} onClick={() => changeTab('preprocessing')}>Preprocessing</button>
          <button type="button" role="tab" aria-selected={tab === 'posting'} className={tab === 'posting' ? 'selected' : ''} onClick={() => changeTab('posting')}>Posting List</button>
        </div>
        <div className="modal-content">
          {tab === 'preprocessing' ? (
            <>
              <form className="inspector-form" onSubmit={handlePreprocessing}>
                <label htmlFor="inspect-text">Input Teks Uji</label>
                <div className="inspector-input-row"><input id="inspect-text" className="select-input" value={text} onChange={(event) => setText(event.target.value)} /><button type="submit" className="btn btn-primary" disabled={loading || !text.trim()}>{loading ? 'Loading...' : 'Inspect'}</button></div>
              </form>
              {preprocessing && <div className="pipeline-list">
                {PREPROCESSING_STAGES.map(({ label, key }) => {
                  const content = preprocessing[key]
                  return <div className={`pipeline-step${key === 'stemmed' ? ' pipeline-final' : ''}`} key={key}>
                    <h3>{label}{Array.isArray(content) ? ` (${content.length} tokens)` : ''}</h3>
                    {Array.isArray(content) ? <TokenList items={content} emphasis={key === 'stemmed'} /> : <p className="pipeline-text">{content || '—'}</p>}
                  </div>
                })}
              </div>}
            </>
          ) : (
            <>
              <form onSubmit={handlePosting} className="inspector-form">
                <label htmlFor="inspect-term">Pilih Term</label>
                <div className="inspector-input-row"><input id="inspect-term" className="select-input" value={term} onChange={(event) => setTerm(event.target.value)} placeholder="Contoh: pantai" /><select className="select-input index-select" aria-label="Index" value={index} onChange={(event) => setIndex(event.target.value)}><option value="wisata_custom">Custom</option><option value="wisata_baseline">Baseline</option></select><button type="submit" className="btn btn-primary" disabled={loading || !term.trim()}>{loading ? 'Loading...' : 'Inspect'}</button></div>
              </form>
              {posting && <>
                <div className="post-metrics"><span>DF: <strong>{posting.df ?? 0}</strong> documents</span><span>Total TF: <strong>{posting.tf ?? 0}</strong></span><span>Field: <strong>{posting.field || '—'}</strong></span></div>
                <div className="table-scroll"><table className="data-table"><thead><tr><th>Doc ID</th><th>Term Frequency</th></tr></thead><tbody>{Array.isArray(posting.postings) && posting.postings.length ? posting.postings.map((item, i) => <tr key={`${item.doc_id}-${i}`}><td className="mono accent">{item.doc_id}</td><td>{item.term_freq ?? '—'}</td></tr>) : <tr><td colSpan={2} className="muted-small">Term tidak ditemukan pada indeks terpilih.</td></tr>}</tbody></table></div>
                <p className="muted-small inspector-note">Backend saat ini belum mengirimkan judul artikel, positions, atau IDF untuk setiap posting.</p>
              </>}
            </>
          )}
          {error && <div className="message error-message" role="alert">{error}</div>}
          {!(tab === 'preprocessing' ? preprocessing : posting) && !error && <p className="muted-small inspector-note">Klik Inspect untuk mengambil data asli dari API.</p>}
        </div>
        <div className="modal-footer"><button type="button" className="btn btn-outline" onClick={onClose}>Close</button></div>
      </section>
    </div>
  )
}