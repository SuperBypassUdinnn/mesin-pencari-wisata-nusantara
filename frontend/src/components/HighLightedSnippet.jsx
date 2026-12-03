import { Fragment } from 'react'

// Only <em> markers from the search API are interpreted; all other text stays escaped.
export default function HighlightedSnippet({ snippet }) {
  const parts = String(snippet || '').split(/(<em>[\s\S]*?<\/em>)/gi)
  return (
    <p className="result-snippet">
      {parts.map((part, index) => {
        const highlighted = /^<em>[\s\S]*<\/em>$/i.test(part)
        const cleanText = highlighted ? part.replace(/^<em>/i, '').replace(/<\/em>$/i, '') : part
        return <Fragment key={index}>{highlighted ? <mark>{cleanText}</mark> : cleanText}</Fragment>
      })}
    </p>
  )
}