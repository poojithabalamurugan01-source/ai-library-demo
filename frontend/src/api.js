// The front end's only door to the back end. One function per endpoint.
// There is no logic here: FastAPI decides what each user may see and do.

// The people in the demo role switcher. At deployment the switcher goes
// away and Entra ID sign-in says who the user is.
const DEMO_USERS = [
  { id: 'u1', name: 'Maya Lindqvist', role_label: 'Library User' },
  { id: 'u2', name: 'Tomas Reyes', role_label: 'Curator' },
  { id: 'u3', name: 'Ingrid Okafor', role_label: 'AI Library Owner' },
]

let currentUserId = DEMO_USERS[0].id

async function request(path, { json, ...options } = {}) {
  const headers = { 'X-Demo-User': currentUserId, ...options.headers }
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(json)
  }
  // X-Demo-User tells the back end which demo user is "signed in".
  const response = await fetch(path, { ...options, headers })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    // FastAPI sends validation problems as a list and other errors as text.
    const detail = Array.isArray(body.detail) ? body.detail[0]?.msg : body.detail
    throw Object.assign(new Error(detail || `Request failed (${response.status})`), { status: response.status })
  }
  return response.json()
}

const itemPath = (id) => `/api/items/${encodeURIComponent(id)}`

// ---- Demo role switcher ----

export function listDemoUsers() {
  return Promise.resolve(DEMO_USERS)
}

export function setDemoUser(id) {
  currentUserId = id
  return getMe()
}

// ---- GET /api/me ----

export function getMe() {
  return request('/api/me')
}

// ---- GET /api/items ----

export function listItems({ q = '', type = '', platform = '', onlyMine = true, sort = 'relevance' } = {}) {
  const params = new URLSearchParams({ q, only_mine: onlyMine, sort })
  if (type) params.set('type', type)
  if (platform) params.set('platform', platform)
  return request(`/api/items?${params}`)
}

// ---- GET /api/items/{id} ----

export function getItem(id) {
  return request(itemPath(id))
}

// ---- POST /api/items/{id}/open ----
// Records the use. Returns { kind: 'open', url } or { kind: 'copy', text }.

export function openItem(id) {
  return request(`${itemPath(id)}/open`, { method: 'POST' })
}

// ---- POST /api/items/{id}/reviews ----

export function addReview(id, { stars, comment = '' }) {
  return request(`${itemPath(id)}/reviews`, { method: 'POST', json: { stars, comment } })
}

// ---- POST /api/items/{id}/access-requests ----

export function requestAccess(id) {
  return request(`${itemPath(id)}/access-requests`, { method: 'POST' })
}

// ---- GET /api/requests ---- (curator, owner)

export function listRequests() {
  return request('/api/requests')
}

// ---- POST /api/requests/{id}/decision ---- (curator, owner)

export function decideRequest(id, { decision, note = '' }) {
  return request(`/api/requests/${encodeURIComponent(id)}/decision`, { method: 'POST', json: { decision, note } })
}

// ---- GET /api/publish/options ----
// The choices the publish form offers this user.

export function getPublishOptions() {
  return request('/api/publish/options')
}

// ---- POST /api/items/draft ----
// Returns { draft, drafted_by, similar }. Saves nothing.

export function draftItem(pasted) {
  return request('/api/items/draft', { method: 'POST', json: pasted })
}

// ---- POST /api/items ----
// Saves the card as "submitted" and puts it in the curator's queue.

export function createItem(card) {
  return request('/api/items', { method: 'POST', json: card })
}

// ---- GET /api/my/items ----

export function listMyItems() {
  return request('/api/my/items')
}

// ---- POST /api/items/{id}/verify ---- (the item's owner)

export function verifyItem(id) {
  return request(`${itemPath(id)}/verify`, { method: 'POST' })
}

// ---- POST /api/demo/reset ---- (AI Library Owner, demo mode only)

export function resetDemo() {
  return request('/api/demo/reset', { method: 'POST' })
}
