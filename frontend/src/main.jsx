import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import OpeningPage from './components/OpeningPage.jsx'
import './styles.css'

// "/?opening=<item id>" is the page a made-up demo item opens in a new tab.
const openingId = new URLSearchParams(window.location.search).get('opening')

createRoot(document.getElementById('root')).render(
  <React.StrictMode>{openingId ? <OpeningPage id={openingId} /> : <App />}</React.StrictMode>,
)
