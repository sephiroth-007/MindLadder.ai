import { useEffect, useState } from 'react'
import { prewarm } from './images.js'
import { topicQueries, registerTopic } from './mockContent.js'
import { generateTopic, GEMINI_ON } from './gemini.js'
import { exactMatch, looseMatch } from './ask.js'
import { api, USING_MOCK } from './api.js'
import CardScreen from './components/CardScreen.jsx'
import Dashboard from './components/Dashboard.jsx'
import Picker from './components/Picker.jsx'

const KEY = 'lt-history'
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || [] } catch { return [] } }
const save = (h) => { try { localStorage.setItem(KEY, JSON.stringify(h)) } catch {} }

export default function App() {
  const [screen, setScreen] = useState('picker'); const [sid, setSid] = useState(null); const [topic, setTopic] = useState('moon-animal'); const [err, setErr] = useState(false); const [hist, setHist] = useState(load); const [asking, setAsking] = useState(''); const [msg, setMsg] = useState('')
  const [topics, setTopics] = useState(null)
  useEffect(() => { if (!USING_MOCK) api.topics().then(setTopics).catch(() => {}) }, [])
  const upsert = (sid, patch) => setHist((h) => { const i = h.findIndex((x) => x.sid === sid); const n = i < 0 ? [{ sid, ...patch, ts: Date.now() }, ...h] : h.map((x, j) => j === i ? { ...x, ...patch, ts: Date.now() } : x); const out = n.slice(0, 20); save(out); return out })
  const clearHist = () => { setHist([]); save([]) }
  const resume = async (h) => {
    try { await api.card(h.sid); setSid(h.sid); setTopic(h.topic); setScreen('card') }
    catch { setHist((x) => { const o = x.filter((i) => i.sid !== h.sid); save(o); return o }) }
  }
  const start = async (t, title) => {
    setErr(false)
    try { const r = await api.startSession(t); setSid(r.session_id); setTopic(t); if (USING_MOCK) prewarm(topicQueries(t)); upsert(r.session_id, { topic: t, title, step: 1, done: false }); setScreen('card') } catch { setErr(true) }
  }
  const ask = async (text) => {
    const q = text.trim(); if (!q) return
    setMsg(''); const local = exactMatch(q); if (local) return start(local)
    const canGen = GEMINI_ON && USING_MOCK // generated topics exist only in the web mock until the backend has a topic endpoint
    setAsking(q); const t = canGen ? await generateTopic(q) : null; setAsking('')
    if (t?.refuse) return setMsg('Let’s explore something else. Ask me another question!')
    if (t) { const id = 'g-' + Math.random().toString(36).slice(2, 8); registerTopic(id, t); return start(id, t.title) }
    const loose = looseMatch(q); if (loose) return start(loose)
    setMsg(canGen ? 'I couldn’t build cards just now. Try again, or tap a card!' : 'Try moon, sky, clouds, rainbow or sea. Or tap a card!')
  }
  if (screen === 'picker') return <Picker topics={topics} onAsk={ask} asking={asking} msg={msg} canGen={GEMINI_ON && USING_MOCK} history={hist} onResume={resume} onClear={clearHist} onStart={start} onDash={() => setScreen('dash')} err={err} mock={USING_MOCK} />
  return (
    <div className="deck" data-topic={topic}>
    <main>
      <header><button className="brand" onClick={() => setScreen('picker')}>Little Thinkers</button>
        <button className="ghost" onClick={() => setScreen('dash')}>Grown-ups</button></header>
      {screen === 'card' && <CardScreen key={sid} sessionId={sid} onProgress={(c) => c.kind === 'step' ? upsert(sid, { step: c.step }) : c.kind === 'next_cards' && upsert(sid, { done: true })} onPickTopic={start} onHome={() => setScreen('picker')} />}
      {screen === 'dash' && <Dashboard sessionId={sid} onBack={() => setScreen(sid ? 'card' : 'picker')} />}
      {USING_MOCK && <footer>Demo mode: mock data</footer>}
    </main>
    </div>
  )
}
