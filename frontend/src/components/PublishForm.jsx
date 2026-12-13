import { useEffect, useState } from 'react'
import * as api from '../api.js'
import MyListings from './MyListings.jsx'
import { PlatformChip, TypeChip } from './Bits.jsx'

const EMPTY_PASTE = { platform: '', type: 'agent', open_url: '', instructions: '', connectors: '' }
const EMPTY_CARD = {
  name: '',
  description: '',
  department: '',
  data_sensitivity: '',
  good_for: '',
  how_to: '',
  search_tags: '',
}

const lines = (text) => text.split('\n')
const DRAFTED_BY = {
  rules: 'Drafted by simple rules, not by AI. Check every field before you submit.',
  model: 'Drafted by AI. Check every field before you submit.',
}

function Field({ label, hint, children }) {
  return (
    <label className="field">
      <span className="field-label">{label}</span>
      {children}
      {hint && <span className="field-hint">{hint}</span>}
    </label>
  )
}

function Choices({ value, onChange, options, placeholder }) {
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} required>
      {placeholder && <option value="">{placeholder}</option>}
      {options.map((o) => (
        <option key={o.key} value={o.key}>
          {o.label}
        </option>
      ))}
    </select>
  )
}

// Paste, draft, correct, submit: one screen, no page change. Every rule
// (who may publish where, what is valid) is checked by the back end; this
// shows its answers.
export default function PublishForm({ userId, notify, onChanged }) {
  const [options, setOptions] = useState(null)
  const [paste, setPaste] = useState(EMPTY_PASTE)
  const [card, setCard] = useState(null) // null until a draft comes back
  const [draftInfo, setDraftInfo] = useState(null) // { drafted_by, similar }
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [listVersion, setListVersion] = useState(0)

  useEffect(() => {
    setOptions(null)
    setCard(null)
    setDraftInfo(null)
    setError('')
    api
      .getPublishOptions()
      .then((o) => {
        setOptions(o)
        setPaste({ ...EMPTY_PASTE, platform: o.platforms[0]?.key || '' })
      })
      .catch((e) => setError(e.message))
  }, [userId])

  const setP = (key) => (value) => setPaste({ ...paste, [key]: value })
  const setC = (key) => (value) => setCard({ ...card, [key]: value })

  async function draft(e) {
    e.preventDefault()
    setBusy('draft')
    setError('')
    try {
      const result = await api.draftItem(paste)
      setCard({
        ...EMPTY_CARD,
        name: result.draft.name,
        description: result.draft.description,
        good_for: result.draft.good_for.join('\n'),
        how_to: result.draft.how_to.join('\n'),
        search_tags: result.draft.search_tags.join(', '),
      })
      setDraftInfo({ drafted_by: result.drafted_by, similar: result.similar })
    } catch (err) {
      setError(err.message)
    }
    setBusy('')
  }

  async function submit(e) {
    e.preventDefault()
    setBusy('submit')
    setError('')
    try {
      const saved = await api.createItem({
        ...paste,
        ...card,
        good_for: lines(card.good_for),
        how_to: lines(card.how_to),
        search_tags: card.search_tags.split(','),
      })
      notify(`Submitted: ${saved.name} is waiting for a curator`)
      setCard(null)
      setDraftInfo(null)
      setPaste({ ...EMPTY_PASTE, platform: paste.platform })
      setListVersion((v) => v + 1)
      onChanged()
    } catch (err) {
      setError(err.message)
    }
    setBusy('')
  }

  if (!options) return error ? <p className="empty">{error}</p> : <div aria-busy="true" />

  if (options.platforms.length === 0) {
    return <p className="empty">You need access to an AI tool before you can add something built on it.</p>
  }

  return (
    <div className="publish">
      <form className="request publish-step" onSubmit={draft}>
        <h2>1. Paste what you built</h2>
        <div className="field-row">
          <Field label="AI tool">
            <Choices value={paste.platform} onChange={setP('platform')} options={options.platforms} />
          </Field>
          <Field label="Type">
            <Choices value={paste.type} onChange={setP('type')} options={options.types} />
          </Field>
        </div>
        <Field label="Link that opens it" hint="Optional for a prompt. Must start with https://">
          <input
            type="url"
            value={paste.open_url}
            onChange={(e) => setP('open_url')(e.target.value)}
            placeholder="https://"
          />
        </Field>
        <Field label="Its instructions or prompt text" hint="Paste them as they are. They become the copyable part of the card.">
          <textarea
            rows={7}
            value={paste.instructions}
            onChange={(e) => setP('instructions')(e.target.value)}
            required
            minLength={20}
            maxLength={8000}
          />
        </Field>
        <Field label="Connectors or data it needs" hint="Optional. For example: Finance data warehouse (read only)">
          <input type="text" value={paste.connectors} onChange={(e) => setP('connectors')(e.target.value)} />
        </Field>
        <button type="submit" className="btn btn-primary" disabled={busy !== ''}>
          {busy === 'draft' ? 'Drafting…' : card ? 'Draft again' : 'Draft the card'}
        </button>
        {error && !card && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </form>

      {card && (
        <form className="request publish-step" onSubmit={submit}>
          <h2>2. Check the draft</h2>
          <p className="drafted-by">{DRAFTED_BY[draftInfo.drafted_by]}</p>

          {draftInfo.similar.length > 0 && (
            <div className="similar" role="note">
              <strong>Already in the library?</strong>
              <span className="muted"> These look similar. If one does the job, you may not need a new card.</span>
              <ul>
                {draftInfo.similar.map((s) => (
                  <li key={s.id}>
                    <span className="similar-name">{s.name}</span>
                    <TypeChip type={s.type} label={s.type_label} />
                    <PlatformChip platform={s.platform} label={s.platform_label} />
                    {!s.has_access && <span className="tag">You don't have this AI tool</span>}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <Field label="Name">
            <input type="text" value={card.name} onChange={(e) => setC('name')(e.target.value)} required maxLength={200} />
          </Field>
          <Field label="Description">
            <textarea rows={3} value={card.description} onChange={(e) => setC('description')(e.target.value)} required />
          </Field>
          <div className="field-row">
            <Field label="Department">
              <Choices
                value={card.department}
                onChange={setC('department')}
                options={options.departments}
                placeholder="Choose…"
              />
            </Field>
            <Field label="Data it handles" hint="Your decision. This is never drafted for you.">
              <Choices
                value={card.data_sensitivity}
                onChange={setC('data_sensitivity')}
                options={options.data_sensitivities}
                placeholder="Choose…"
              />
            </Field>
          </div>
          <Field label="Good for" hint="One per line">
            <textarea rows={3} value={card.good_for} onChange={(e) => setC('good_for')(e.target.value)} />
          </Field>
          <Field label="How to use it" hint="One step per line">
            <textarea rows={3} value={card.how_to} onChange={(e) => setC('how_to')(e.target.value)} />
          </Field>
          <Field label="Search tags" hint="Separated by commas">
            <input type="text" value={card.search_tags} onChange={(e) => setC('search_tags')(e.target.value)} />
          </Field>
          <button type="submit" className="btn btn-primary" disabled={busy !== ''}>
            {busy === 'submit' ? 'Submitting…' : 'Submit for review'}
          </button>
          <span className="muted small"> A curator approves it before it appears in the library.</span>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
        </form>
      )}

      <MyListings userId={userId} version={listVersion} notify={notify} onChanged={onChanged} />
    </div>
  )
}
