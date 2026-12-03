import { ExternalLink, ThumbsDown, ThumbsUp } from 'lucide-react'
import HighlightedSnippet from './HighLightedSnippet.jsx'

function formatScore(value) {
  const parsed = Number(value)
  return value !== null && value !== undefined && Number.isFinite(parsed) ? parsed.toFixed(3) : 'N/A'
}

export default function ResultCard({ result, feedbackValue, onFeedback, allowFeedback = false, compact = false }) {
  const docId = result?.doc_id ?? result?.document_id ?? null
  const link = /^https?:\/\//i.test(result?.url || '') ? result.url : ''
  const badges = [result?.badges?.source, result?.badges?.location, result?.badges?.category].filter(Boolean)
  const ready = allowFeedback && Boolean(docId)

  return (
    <article className={`result-card${compact ? ' result-card-compact' : ''}`}>
      <div className="result-topline">
        <span className="rank-label">RANK #{result?.rank ?? '—'}</span>
        <span className="score-pill">Score: {formatScore(result?.score)}</span>
      </div>
      <h3 className="result-title">{result?.title || 'Artikel tanpa judul'}</h3>
      <HighlightedSnippet snippet={result?.snippet || 'Potongan isi artikel belum tersedia.'} />
      {badges.length > 0 && <div className="badge-row">{badges.map((badge, index) => <span className={`meta-badge meta-badge-${index}`} key={`${badge}-${index}`}>{badge}</span>)}</div>}
      <div className="result-actions">
        {link ? (
          <a className="original-link" href={link} target="_blank" rel="noopener noreferrer">Read original article <ExternalLink size={13} aria-hidden="true" /></a>
        ) : <span className="muted-small">Source link unavailable</span>}
        {allowFeedback && (
          <div className="feedback-buttons" role="group" aria-label="Tandai relevansi artikel">
            <button type="button" disabled={!ready} className={`icon-feedback${feedbackValue === 'relevant' ? ' selected-relevant' : ''}`} aria-pressed={feedbackValue === 'relevant'} title={ready ? 'Relevant' : 'Backend belum menyediakan doc_id'} onClick={() => onFeedback(docId, 'relevant')}><ThumbsUp size={17} aria-hidden="true"/><span className="sr-only">Relevant</span></button>
            <button type="button" disabled={!ready} className={`icon-feedback${feedbackValue === 'non_relevant' ? ' selected-nonrelevant' : ''}`} aria-pressed={feedbackValue === 'non_relevant'} title={ready ? 'Not relevant' : 'Backend belum menyediakan doc_id'} onClick={() => onFeedback(docId, 'non_relevant')}><ThumbsDown size={17} aria-hidden="true"/><span className="sr-only">Not relevant</span></button>
          </div>
        )}
      </div>
    </article>
  )
}