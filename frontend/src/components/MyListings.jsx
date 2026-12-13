import { useEffect, useState } from 'react'
import * as api from '../api.js'
import { formatDate } from './Bits.jsx'

// The caller's own cards. The API says what each one's status is and
// whether it needs a re-check; this only shows it.
export default function MyListings({ userId, version, notify, onChanged }) {
  const [listings, setListings] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    setError('')
    api.listMyItems().then(setListings).catch((e) => setError(e.message))
  }, [userId, version])

  async function confirm(listing) {
    try {
      const updated = await api.verifyItem(listing.id)
      setListings(listings.map((l) => (l.id === updated.id ? updated : l)))
      notify(`Confirmed: ${listing.name} is still accurate`)
      onChanged()
    } catch (e) {
      notify(e.message)
    }
  }

  if (error) return <p className="empty">{error}</p>
  if (!listings) return <div aria-busy="true" />

  return (
    <section className="my-listings">
      <h2 className="section-label">My listings</h2>
      {listings.length === 0 && <p className="empty">You haven't added anything yet.</p>}
      <ul className="requests">
        {listings.map((l) => (
          <li key={l.id} className="request listing">
            <div className="listing-main">
              <div className="chips">
                <span className={`tag tag-status-${l.status}`}>{l.status_label}</span>
                {l.needs_recheck && <span className="tag tag-recheck">Needs re-check</span>}
              </div>
              <h3>{l.name}</h3>
              <p className="meta muted">
                {l.type_label} · {l.platform_label} · Last confirmed {formatDate(l.last_verified)}
              </p>
              {l.curator_note && <p className="note">Curator's note: "{l.curator_note}"</p>}
            </div>
            {l.needs_recheck && (
              <button type="button" className="btn btn-outline" onClick={() => confirm(l)}>
                ✓ Still accurate
              </button>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}
