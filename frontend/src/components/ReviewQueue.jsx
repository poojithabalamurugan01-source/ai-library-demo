import { useEffect, useState } from 'react'
import * as api from '../api.js'
import { PlatformChip, TypeChip, formatDate } from './Bits.jsx'

function RequestCard({ request, onDecide }) {
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  const pending = request.status === 'pending'

  async function decide(decision) {
    setError('')
    try {
      await onDecide(request.id, decision, note)
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <li className="request">
      <div className="chips">
        <span className="tag tag-kind">{request.kind_label}</span>
        <TypeChip type={request.item.type} label={request.item.type_label} />
        <PlatformChip platform={request.item.platform} label={request.item.platform_label} />
        {request.needs_owner_signoff && <span className="tag tag-recheck">Needs owner sign-off</span>}
      </div>
      <h3>{request.item.name}</h3>
      <p className="desc">{request.item.description}</p>
      <dl>
        <dt>Requested by</dt>
        <dd>
          {request.requested_by} · {formatDate(request.created)}
        </dd>
        {request.kind === 'publish' ? (
          <>
            <dt>Owner</dt>
            <dd>
              {request.item.owner} · {request.item.department}
            </dd>
            <dt>Data</dt>
            <dd>{request.item.data_label}</dd>
            <dt>Connects to</dt>
            <dd>{request.item.connectors}</dd>
          </>
        ) : (
          <>
            <dt>Group</dt>
            <dd className="group">{request.access_group}</dd>
          </>
        )}
        {!pending && (
          <>
            <dt>Decision</dt>
            <dd>
              {request.status_label} by {request.decided_by}
              {request.note && <span className="note">"{request.note}"</span>}
            </dd>
          </>
        )}
      </dl>
      {pending && (
        <div className="decide">
          <input
            type="text"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Note (needed when sending back)"
            aria-label={`Note for ${request.item.name}`}
          />
          <button type="button" className="btn btn-primary" onClick={() => decide('approve')}>
            ✓ {request.kind === 'publish' ? 'Approve and publish' : 'Approve'}
          </button>
          <button type="button" className="btn btn-outline" onClick={() => decide('send_back')}>
            Send back
          </button>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
        </div>
      )}
    </li>
  )
}

export default function ReviewQueue({ userId, onChanged, notify }) {
  const [queue, setQueue] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    setQueue(null)
    setError('')
    api.listRequests().then(setQueue).catch((e) => setError(e.message))
  }, [userId])

  async function decide(id, decision, note) {
    setQueue(await api.decideRequest(id, { decision, note }))
    notify(decision === 'approve' ? 'Approved' : 'Sent back')
    onChanged()
  }

  if (error) return <p className="empty">{error}</p>
  if (!queue) return <div aria-busy="true" />

  return (
    <div className="queue">
      <div className="counters">
        <div>
          <span className="count">{queue.counts.waiting}</span>
          <span>Waiting for you</span>
        </div>
        <div>
          <span className="count">{queue.counts.waiting_for_grant}</span>
          <span>Approved, waiting for grant</span>
        </div>
        <div>
          <span className="count">{queue.counts.sent_back}</span>
          <span>Sent back</span>
        </div>
      </div>

      <h2 className="section-label">Waiting for a decision</h2>
      {queue.waiting.length === 0 && <p className="empty">Nothing is waiting. You're up to date.</p>}
      <ul className="requests">
        {queue.waiting.map((r) => (
          <RequestCard key={r.id} request={r} onDecide={decide} />
        ))}
      </ul>

      {queue.decided.length > 0 && (
        <>
          <h2 className="section-label">Decided</h2>
          <ul className="requests">
            {queue.decided.map((r) => (
              <RequestCard key={r.id} request={r} onDecide={decide} />
            ))}
          </ul>
        </>
      )}
    </div>
  )
}
