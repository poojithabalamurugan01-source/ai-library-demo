import { useEffect, useState } from 'react'

const SUGGESTIONS = ['summarize a regulatory update', 'check a contract', 'meeting notes to actions', 'cash flow']
const TYPES = [
  ['', 'All types'],
  ['agent', 'Agents'],
  ['prompt', 'Prompts'],
  ['skill', 'Skills'],
  ['plugin', 'Plugins'],
]

function greeting() {
  const hour = new Date().getHours()
  return hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'
}

export default function FindPanel({ me, filters, onChange }) {
  const [text, setText] = useState(filters.q)

  useEffect(() => setText(filters.q), [filters.q])

  // Typing filters the list after a short pause.
  useEffect(() => {
    const timer = setTimeout(() => {
      if (text !== filters.q) onChange({ ...filters, q: text })
    }, 200)
    return () => clearTimeout(timer)
  }, [text])

  return (
    <div className="find">
      <p className="kicker">AI Library</p>
      <p className="greeting">
        {greeting()}, {me.first_name}.
      </p>
      <h1>What do you want to get done?</h1>

      <form
        className="search"
        role="search"
        onSubmit={(e) => {
          e.preventDefault()
          onChange({ ...filters, q: text })
        }}
      >
        <input
          type="search"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Describe it in your own words"
          aria-label="Search the library"
        />
        <button type="submit" aria-label="Search">
          →
        </button>
      </form>

      <div className="row">
        <span className="row-label">Try</span>
        {SUGGESTIONS.map((s) => (
          <button key={s} type="button" className="pill" onClick={() => onChange({ ...filters, q: s })}>
            {s}
          </button>
        ))}
      </div>

      <div className="row">
        <span className="row-label">Type</span>
        {TYPES.map(([value, label]) => (
          <button
            key={value}
            type="button"
            className={`pill${filters.type === value ? ' pill-on' : ''}`}
            aria-pressed={filters.type === value}
            onClick={() => onChange({ ...filters, type: value })}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="row">
        <span className="row-label">AI tool</span>
        <button
          type="button"
          className={`pill${filters.platform === '' ? ' pill-on' : ''}`}
          aria-pressed={filters.platform === ''}
          onClick={() => onChange({ ...filters, platform: '' })}
        >
          All tools
        </button>
        {me.platforms.map((p) => (
          <button
            key={p.key}
            type="button"
            className={`pill${filters.platform === p.key ? ' pill-on' : ''}`}
            aria-pressed={filters.platform === p.key}
            onClick={() => onChange({ ...filters, platform: p.key })}
          >
            <span className={`dot dot-${p.key}`} aria-hidden="true" /> {p.label}
          </button>
        ))}
      </div>

      <div className="tools">
        <label className="switch">
          <input
            type="checkbox"
            checked={filters.onlyMine}
            onChange={(e) => onChange({ ...filters, onlyMine: e.target.checked })}
          />
          Only AI tools I can use
        </label>
        <span className="muted-dark">
          Your AI tools:{' '}
          {me.platforms
            .filter((p) => p.has_access)
            .map((p) => p.label)
            .join(', ') || 'none yet'}
        </span>
      </div>
    </div>
  )
}
