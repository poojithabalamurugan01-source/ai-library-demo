// Small display pieces shared by the screens. No logic beyond formatting.

const TYPE_ICONS = { agent: '◉', prompt: '≡', skill: '✦', plugin: '⏚' }

export function TypeChip({ type, label }) {
  return (
    <span className="chip chip-type">
      <span aria-hidden="true">{TYPE_ICONS[type]}</span> {label}
    </span>
  )
}

export function PlatformChip({ platform, label }) {
  return (
    <span className="chip chip-platform">
      <span className={`dot dot-${platform}`} aria-hidden="true" /> {label}
    </span>
  )
}

export function Tag({ tag }) {
  return <span className={`tag tag-${tag.key}`}>{tag.label}</span>
}

export function Stars({ value }) {
  const rounded = Math.round(value || 0)
  return (
    <span className="stars" aria-hidden="true">
      {'★'.repeat(rounded)}
      <span className="stars-off">{'★'.repeat(5 - rounded)}</span>
    </span>
  )
}

export function Rating({ rating, count }) {
  if (!count) return <span className="muted">No ratings yet</span>
  return (
    <span className="rating" aria-label={`Rated ${rating} out of 5 by ${count} ${count === 1 ? 'person' : 'people'}`}>
      <Stars value={rating} /> <strong>{rating.toFixed(1)}</strong> <span className="muted">({count})</span>
    </span>
  )
}

export function ActionButton({ action, onClick, wide }) {
  const cls = action.kind === 'open' || action.kind === 'copy' ? 'btn btn-primary' : 'btn btn-outline'
  return (
    <button
      type="button"
      className={`${cls}${wide ? ' btn-wide' : ''}`}
      disabled={action.kind === 'pending'}
      onClick={(e) => {
        e.stopPropagation()
        onClick()
      }}
    >
      {action.label}
    </button>
  )
}

export function formatDate(iso) {
  return new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' })
}
