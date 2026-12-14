import { useEffect, useState } from 'react'
import * as api from '../api.js'
import { PlatformChip, TypeChip } from './Bits.jsx'

// Shown in a new tab when someone opens a made-up demo item. The library
// lists and links items; it does not host them, so there is nothing to run.
export default function OpeningPage({ id }) {
  const [item, setItem] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.getItem(id).then(setItem).catch((e) => setError(e.message))
  }, [id])

  return (
    <main className="opening">
      <header className="brand">
        <span className="mark" aria-hidden="true" />
        <span className="brand-name">AI Library</span>
        <span className="brand-demo">demo</span>
      </header>

      {error && (
        <p className="opening-lede" role="alert">
          This item could not be found ({error}).
        </p>
      )}

      {item && (
        <>
          <p className="kicker">Leaving the library</p>
          <h1>
            This is where {item.name} would open in {item.platform_label}.
          </h1>
          <div className="chips opening-chips">
            <TypeChip type={item.type} label={item.type_label} />
            <PlatformChip platform={item.platform} label={item.platform_label} />
          </div>
          <p className="opening-lede">
            The AI Library lists approved items and links to them. It does not host or run them. The items in this demo
            are made up, so there is no real {item.type_label.toLowerCase()} behind this link.
          </p>
          <p className="opening-lede">
            A card with a real link, pasted by its owner on the Publish screen, opens that link directly.
          </p>
        </>
      )}

      <a className="btn btn-primary opening-back" href="/">
        Back to the library
      </a>
    </main>
  )
}
