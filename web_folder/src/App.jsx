import { useEffect, useState } from 'react'
import { prewarm } from './images.js'
import { IMG_QUERIES } from './mock.js'
import { api, USING_MOCK } from './api.js'
import CardScreen from './components/CardScreen.jsx'
import Dashboard from './components/Dashboard.jsx'
import Picker from './components/Picker.jsx'

const KEY = 'lt-history'
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || [] } catch { return [] } }
const save = (h) => { try { localStorage.setItem(KEY, JSON.stringify(h)) } catch {} }

export default function App() {
  const [screen, setScreen] = useState('picker'); const [sid, setSid] = useState(null); const [topic, setTopic] = useState('moon-animal'); const [err, setErr] = useState(false); const [hist, setHist] = useState(load)
  const upsert = (sid, patch) => setHist((h) => { const i = h.findIndex((x) => x.sid === sid); const n = i < 0 ? [{ sid, ...patch, ts: Date.now() }, ...h] : h.map((x, j) => j === i ? { ...x, ...patch, ts: Date.now() } : x); const out = n.slice(0, 20); save(out); return out })
  const clearHist = () => { setHist([]); save([]) }
  const resume = async (h) => {
    try { await api.card(h.sid); setSid(h.sid); setTopic(h.topic); setScreen('card') }
    catch { setHist((x) => { const o = x.filter((i) => i.sid !== h.sid); save(o); return o }) }
  }
  useEffect(() => { if (USING_MOCK) prewarm(IMG_QUERIES) }, [])
  const start = async (t) => {
    setErr(false)
    try { const r = await api.startSession(t); setSid(r.session_id); setTopic(t); upsert(r.session_id, { topic: t, step: 1, done: false }); setScreen('card') } catch { setErr(true) }
  }
  if (screen === 'picker') return <Picker history={hist} onResume={resume} onClear={clearHist} onStart={start} onDash={() => setScreen('dash')} err={err} mock={USING_MOCK} />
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
