import { useCallback, useEffect, useState } from 'react'
import * as api from './api.js'
import FindPanel from './components/FindPanel.jsx'
import ItemList from './components/ItemList.jsx'
import ItemDetail from './components/ItemDetail.jsx'
import ReviewQueue from './components/ReviewQueue.jsx'
import PublishForm from './components/PublishForm.jsx'

const START_FILTERS = { q: '', type: '', platform: '', onlyMine: true, sort: 'relevance' }

// Starting up: how many times to ask who the user is, and how long to wait between tries.
const START_ATTEMPTS = 8
const START_RETRY_MS = 8000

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
  const [waking, setWaking] = useState(false)

  const refresh = useCallback(() => setVersion((v) => v + 1), [])

  const notify = useCallback((message) => {
    setToast(message)
    setTimeout(() => setToast(''), 2600)
  }, [])

  useEffect(() => {
    // The cloud database sleeps when idle, and the first request after that
    // fails while it wakes. So keep trying for about a minute before giving up.
    let live = true
    async function start() {
      for (let attempt = 1; live; attempt++) {
        try {
          const user = await api.getMe()
          if (live) {
            setMe(user)
            setWaking(false)
          }
          return
        } catch (e) {
          if (!live) return
          if (attempt === START_ATTEMPTS) {
            setWaking(false)
            setStartError(e.message)
            return
          }
          setWaking(true)
          await new Promise((resolve) => setTimeout(resolve, START_RETRY_MS))
        }
      }
    }
    start()
    api.listDemoUsers().then(setDemoUsers)
    return () => {
      live = false
    }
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

  async function resetDemo() {
    if (!window.confirm('Put all demo data back to its starting state? Ratings, requests and new cards are removed.')) return
    try {
      await api.resetDemo()
      notify('Demo data reset')
      setSelectedId(null)
      refresh()
    } catch (e) {
      notify(e.message)
    }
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
        // The new tab is opened during the click itself: some browsers block
        // a tab that is opened only after waiting for the API to answer.
        const tab = item.action.kind === 'open' ? window.open('', '_blank') : null
        let outcome
        try {
          outcome = await api.openItem(item.id)
        } catch (e) {
          tab?.close()
          throw e
        }
        if (outcome.kind === 'copy') {
          await navigator.clipboard?.writeText(outcome.text).catch(() => {})
          notify('Prompt copied. Paste it into your AI tool.')
        } else {
          const url = new URL(outcome.url, window.location.href).href
          if (tab) {
            tab.opener = null
            tab.location.replace(url)
          } else {
            // The browser refused a new tab, so open it in this one.
            window.location.assign(url)
          }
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
        The library could not start ({startError}). Please wait a minute and reload the page.
      </p>
    )
  }
  if (waking) {
    return (
      <p className="start-error" role="status">
        The library is waking up. This can take up to a minute after it has been idle.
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
          <button type="button" className={view === 'publish' ? 'on' : ''} onClick={() => setView('publish')}>
            Publish
          </button>
          {me.can_review && (
            <button type="button" className={view === 'queue' ? 'on' : ''} onClick={() => setView('queue')}>
              Review queue {waiting > 0 && <span className="badge">{waiting}</span>}
            </button>
          )}
        </nav>

        {view === 'find' ? (
          <FindPanel me={me} filters={filters} onChange={changeFilters} />
        ) : view === 'publish' ? (
          <div className="find">
            <p className="kicker">Publish</p>
            <h1>Add what you've built</h1>
            <p className="lede">
              Paste the link and the instructions. The library drafts the card, you correct it, and a curator approves
              it. The agent stays where you built it; the library only lists it.
            </p>
          </div>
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
            {me.can_reset_demo && (
              <>
                {' · '}
                <button type="button" className="link link-dark" onClick={resetDemo}>
                  Reset demo data
                </button>
              </>
            )}
          </span>
        </footer>
      </section>

      <main className="right">
        {view === 'queue' ? (
          <ReviewQueue userId={me.id} onChanged={refresh} notify={notify} />
        ) : view === 'publish' ? (
          <PublishForm userId={me.id} onChanged={refresh} notify={notify} />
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
              onSort={(sort) => setFilters({ ...filters, sort })}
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
