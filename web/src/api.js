import { mockApi } from './mock.js'
const BASE = import.meta.env.VITE_API_URL
async function req(path, opt = {}) {
  const r = await fetch(BASE + path, { headers: { 'Content-Type': 'application/json' }, ...opt })
  if (!r.ok) throw new Error('HTTP ' + r.status)
  return r.json()
}
const post = (b) => ({ method: 'POST', body: JSON.stringify(b ?? {}) })
export const USING_MOCK = !BASE
export const api = USING_MOCK ? mockApi : {
  startSession: (topic) => req('/sessions', post({ topic })),
  card: (id) => req(`/sessions/${id}/card`),
  answer: (id, body) => req(`/sessions/${id}/answer`, post(body)),
  clue: (id) => req(`/sessions/${id}/clue`, post()),
  summary: (id) => req(`/sessions/${id}/summary`),
}
