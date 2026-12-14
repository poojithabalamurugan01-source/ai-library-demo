import { useEffect, useState } from 'react'
import * as api from '../api.js'
import { ActionButton, PlatformChip, Rating, Stars, Tag, TypeChip, formatDate } from './Bits.jsx'

export default function ItemDetail({ id, version, onBack, onAction, onChanged, notify }) {
  const [item, setItem] = useState(null)
  const [error, setError] = useState('')
  const [stars, setStars] = useState(0)
  const [comment, setComment] = useState('')

  useEffect(() => {
    let live = true
    api
      .getItem(id)
      .then((data) => {
        if (!live) return
        setItem(data)
        setStars(data.my_review?.stars || 0)
        setComment(data.my_review?.comment || '')
      })
      .catch((e) => live && setError(e.message))
    return () => {
      live = false
    }
  }, [id, version])

  if (error) {
    return (
      <div className="detail">
        <button type="button" className="link" onClick={onBack}>
          ← Back
        </button>
        <p className="empty">{error}</p>
      </div>
    )
  }
  if (!item) return <div className="detail" aria-busy="true" />

  async function submitReview(e) {
    e.preventDefault()
    try {
      setItem(await api.addReview(id, { stars, comment }))
      notify('Thanks, your rating is saved')
      onChanged()
    } catch (err) {
      notify(err.message)
    }
  }

  async function copyAsset(asset) {
    await navigator.clipboard?.writeText(asset.content).catch(() => {})
    notify(`${asset.kind} copied`)
  }

  return (
    <div className="detail">
      <button type="button" className="link" onClick={onBack}>
        ← Back
      </button>

      <div className="detail-grid">
        <article>
          <div className="chips">
            <TypeChip type={item.type} label={item.type_label} />
            <span className="tag tag-approved">✓ Approved</span>
            {item.tags.map((t) => (
              <Tag key={t.key} tag={t} />
            ))}
          </div>
          <h2 className="detail-title">{item.name}</h2>
          <p className="detail-desc">{item.description}</p>
          <p className="meta">
            <Rating rating={item.rating} count={item.rating_count} />
          </p>

          <h3>Good for</h3>
          <ul className="checks">
            {item.good_for.map((g) => (
              <li key={g}>{g}</li>
            ))}
          </ul>

          <h3>How to use it</h3>
          <ol className="steps">
            {item.how_to.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ol>

          <h3>Building blocks</h3>
          <p className="muted small">Copy these to rebuild it on an AI tool you do have.</p>
          {item.assets.map((a) => (
            <div key={a.kind} className="asset">
              <div className="asset-head">
                <strong>{a.kind}</strong>
                <button type="button" className="link" onClick={() => copyAsset(a)}>
                  Copy
                </button>
              </div>
              <pre>{a.content}</pre>
            </div>
          ))}

          <h3>Ratings and comments</h3>
          <form className="review-form" onSubmit={submitReview}>
            <div className="star-input" role="radiogroup" aria-label="Your rating">
              {[1, 2, 3, 4, 5].map((n) => (
                <button
                  key={n}
                  type="button"
                  role="radio"
                  aria-checked={stars === n}
                  aria-label={`${n} star${n === 1 ? '' : 's'}`}
                  className={n <= stars ? 'on' : ''}
                  onClick={() => setStars(n)}
                >
                  ★
                </button>
              ))}
            </div>
            <textarea
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="What was it good or bad at? (optional)"
              aria-label="Your comment"
              rows={2}
            />
            <button type="submit" className="btn btn-outline" disabled={stars === 0}>
              {item.my_review ? 'Update my rating' : 'Save my rating'}
            </button>
          </form>
          <ul className="comments">
            {item.comments.map((c, i) => (
              <li key={i}>
                <Stars value={c.stars} /> <strong>{c.name}</strong>
                <p>{c.comment}</p>
              </li>
            ))}
          </ul>
        </article>

        <aside className="use-card" aria-label="Use it">
          <h3>Use it</h3>
          <ActionButton action={item.action} onClick={() => onAction(item)} wide />
          <div className={`access ${item.has_access ? 'access-yes' : 'access-no'}`}>
            <strong>{item.has_access ? '✓ You have access' : 'Access needed'}</strong>
            <span className="group">{item.access_group}</span>
            <span className="muted small">
              {item.has_access
                ? 'Checked against your directory groups when you signed in.'
                : item.action.kind === 'pending'
                  ? 'Your request is with the curators. A Platform Admin grants it after approval.'
                  : 'Request access, or copy the building blocks to use on another AI tool.'}
            </span>
          </div>
          {item.sent_back && (
            <div className="sent-back" role="note">
              <strong>Your last request was sent back</strong>
              <span>"{item.sent_back.note}"</span>
              <span className="muted small">
                {item.sent_back.decided_by && `Reviewed by ${item.sent_back.decided_by}. `}You can request access again.
              </span>
            </div>
          )}
          <dl>
            <dt>Tool</dt>
            <dd>
              <PlatformChip platform={item.platform} label={item.platform_label} />
            </dd>
            <dt>Feed</dt>
            <dd>{item.feed_label}</dd>
            <dt>Last verified</dt>
            <dd>{formatDate(item.last_verified)}</dd>
            <dt>Owner</dt>
            <dd>
              {item.owner}
              <br />
              <span className="muted small">{item.department}</span>
            </dd>
            <dt>Data</dt>
            <dd>{item.data_label}</dd>
            <dt>Version</dt>
            <dd>
              {item.version} · updated {formatDate(item.updated)}
            </dd>
          </dl>
        </aside>
      </div>
    </div>
  )
}
