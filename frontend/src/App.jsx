import { useCallback, useEffect, useState } from 'react'
import * as api from './api.js'
import FindPanel from './components/FindPanel.jsx'
import ItemList from './components/ItemList.jsx'
import ItemDetail from './components/ItemDetail.jsx'
import ReviewQueue from './components/ReviewQueue.jsx'

const START_FILTERS = { q: '', type: '', platform: '', onlyMine: true }

export default function App() {
  const [me, setMe] = useState(null)
  const [demoUsers, setDemoUsers] = useState([])
  const [view, setView] = useState('find')
  const [filters, setFilters] = useState(START_FILTERS)
  const [result, setResult] = useState(null)
  const [selectedId, setSelectedId] = useState(null)
  const [waiting, setWaiting] = useState(0)
  const [version, setVersion] = useState(0)
  const [toast, setToast] = useState('')
  const [startError, setStartError] = useState('')

  const refresh = useCallback(() => setVersion((v) => v + 1), [])

  const notify = useCallback((message) => {
    setToast(message)
    setTimeout(() => setToast(''), 2600)
  }, [])

  useEffect(() => {
    api.getMe().then(setMe).catch((e) => setStartError(e.message))
    api.listDemoUsers().then(setDemoUsers)
  }, [])

  useEffect(() => {
    if (!me) return
    api.listItems(filters).then(setResult)
    // The badge on the Review queue tab. Only reviewers may ask for the queue.
    if (me.can_review) api.listRequests().then((queue) => setWaiting(queue.counts.waiting))
    else setWaiting(0)
  }, [me, filters, version])

  async function switchUser(id) {
    setMe(await api.setDemoUser(id))
    setView('find')
    setSelectedId(null)
    setFilters(START_FILTERS)
  }

  function changeFilters(next) {
    setFilters(next)
    setSelectedId(null)
    setView('find')
  }

  // The API decides what the button does; this only carries it out.
  async function runAction(item) {
    try {
      if (item.action.kind === 'request') {
        await api.requestAccess(item.id)
        notify('Access requested. A curator will review it.')
      } else {
        const outcome = await api.openItem(item.id)
        if (outcome.kind === 'copy') {
          await navigator.clipboard?.writeText(outcome.text).catch(() => {})
          notify('Prompt copied. Paste it into your AI tool.')
        } else {
          window.open(outcome.url, '_blank', 'noopener')
          notify(`Opening ${item.name} in ${item.platform_label}`)
        }
      }
      refresh()
    } catch (e) {
      notify(e.message)
    }
  }

  if (startError) {
    return (
      <p className="start-error" role="alert">
        The library can't reach its back end ({startError}). Start the FastAPI server on port 8000 and reload.
      </p>
    )
  }
  if (!me) return null

  return (
    <div className="app">
      <section className="left">
        <header className="brand">
          <span className="mark" aria-hidden="true" />
          <span className="brand-name">AI Library</span>
          <span className="brand-demo">demo</span>
        </header>

        <nav aria-label="Main">
          <button type="button" className={view === 'find' ? 'on' : ''} onClick={() => setView('find')}>
            Find
          </button>
          {me.can_review && (
            <button type="button" className={view === 'queue' ? 'on' : ''} onClick={() => setView('queue')}>
              Review queue {waiting > 0 && <span className="badge">{waiting}</span>}
            </button>
          )}
        </nav>

        {view === 'find' ? (
          <FindPanel me={me} filters={filters} onChange={changeFilters} />
        ) : (
          <div className="find">
            <p className="kicker">{me.role_label}</p>
            <h1>Review queue</h1>
            <p className="lede">
              Publish requests and access requests in one place. You approve; a Platform Admin grants access in the
              directory. Nothing is published without a person's decision.
            </p>
          </div>
        )}

        <footer className="left-foot">
          <label className="role-switch">
            <span>Demo role</span>
            <select value={me.id} onChange={(e) => switchUser(e.target.value)}>
              {demoUsers.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.role_label} — {u.name}
                </option>
              ))}
            </select>
          </label>
          <span className="muted-dark">
            <strong>{me.name}</strong> · {me.role_label}
          </span>
        </footer>
      </section>

      <main className="right">
        {view === 'queue' ? (
          <ReviewQueue userId={me.id} onChanged={refresh} notify={notify} />
        ) : selectedId ? (
          <ItemDetail
            key={`${selectedId}-${me.id}`}
            id={selectedId}
            version={version}
            onBack={() => setSelectedId(null)}
            onAction={runAction}
            onChanged={refresh}
            notify={notify}
          />
        ) : (
          result && (
            <ItemList
              result={result}
              filters={filters}
              onSelect={setSelectedId}
              onAction={runAction}
              onShowAll={() => setFilters({ ...filters, onlyMine: false })}
            />
          )
        )}
      </main>

      <div className="toast" role="status" aria-live="polite">
        {toast && <span>{toast}</span>}
      </div>
    </div>
  )
}
