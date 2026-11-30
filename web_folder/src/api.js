import { mockApi } from './mock.js'
import IQ from './imageQueries.json'
const BASE = import.meta.env.VITE_API_URL
export const USING_MOCK = !BASE
const strip = (d) => (d || '').replace(/^data:image\/png;base64,/, '')

async function req(path, opt = {}) {
  const r = await fetch(BASE + path, { headers: { 'Content-Type': 'application/json' }, ...opt })
  if (!r.ok) throw new Error('HTTP ' + r.status)
  return r.json()
}
const post = (b) => ({ method: 'POST', body: JSON.stringify(b ?? {}) })

// Adapter: real backend (contract.md shapes) -> the card shape the UI uses. Per-session context only lives in memory.
const ctx = {} // sid -> { card_id, ids: {label: id}, own: id|null, kind, creation }
const toUi = (sid, c) => {
  const x = (ctx[sid] ||= {}); x.card_id = c.card_id
  if (c.state === 'next_cards') {
    const choices = (c.next_cards || []).filter((n) => n.topic_id).map((n) => ({ topic: n.topic_id, label: n.label, icon: '✨', image_url: n.image?.url, image_query: IQ['next:' + n.id] }))
    return { kind: 'next_cards', text: c.text, choices, learned: x.creation ? { title: x.creation, facts: [], image_query: null } : null }
  }
  const inp = c.input || { kind: 'ack' }; x.kind = inp.kind; x.ids = {}; x.own = null
  const chips = []
  ;(inp.chips || []).forEach((ch) => { if (ch.own_idea) x.own = ch.id; else { chips.push(ch.label); x.ids[ch.label] = ch.id } })
  return {
    kind: 'step', step: c.step, total: c.total_steps, text: c.text,
    image_url: c.image?.url, credit: c.image?.credit, image_query: IQ[c.card_id],
    input: inp.kind === 'draw' ? 'draw' : inp.kind === 'ack' ? 'none' : 'chips', // multi_chips: one tap is valid (min 1)
    chips, own_idea: !!x.own, chip_icons: {}, clue_count: c.clues?.available || 0,
  }
}

const real = {
  topics: async () => (await req('/health')).topics,
  startSession: async (topic) => { const r = await req('/sessions', post({ topic })); delete ctx[r.session_id]; return r },
  card: async (id) => toUi(id, await req(`/sessions/${id}/card`)),
  answer: async (id, b) => {
    const x = ctx[id] || {}; const body = { card_id: x.card_id }
    if (b.type === 'chip') body.chip_ids = [x.ids[b.chip]]
    else if (b.type === 'reveal') body.reveal = true
    else if (b.type === 'drawing') body.drawing_png_base64 = strip(b.drawing_png)
    else if (b.type === 'own_idea') { body.chip_ids = [x.own]; body.drawing_png_base64 = strip(b.drawing_png) }
    const r = await req(`/sessions/${id}/answer`, post(body))
    if (r.creation?.text) x.creation = r.creation.text
    return { praise: r.feedback || null, question: '' }
  },
  clue: async (id) => { const r = await req(`/sessions/${id}/clue`, post({ card_id: ctx[id]?.card_id })); return { level: r.level, text: r.text, can_reveal: r.reveal_available } },
  fallback: (id, reason = 'timeout') => req(`/sessions/${id}/fallback`, post({ reason })).catch(() => {}),
  summary: async (id) => { const s = await req(`/sessions/${id}/summary`); return { ...s, guesses: s.guesses_tapped } },
}
export const api = USING_MOCK ? mockApi : real
