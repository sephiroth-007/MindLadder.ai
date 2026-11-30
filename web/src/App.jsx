import { useState } from 'react'
import { api, USING_MOCK } from './api.js'
import CardScreen from './components/CardScreen.jsx'
import Dashboard from './components/Dashboard.jsx'

const TOPICS = [
  { id: 'moon-animal', label: 'Invent a moon animal', icon: '🌙' },
  { id: 'sky-blue', label: 'Why is the sky blue?', icon: '☀️' },
]
export default function App() {
  const [screen, setScreen] = useState('picker'); const [sid, setSid] = useState(null); const [topic, setTopic] = useState('moon-animal'); const [err, setErr] = useState(false)
  const start = async (t) => {
    setErr(false)
    try { const r = await api.startSession(t); setSid(r.session_id); setTopic(t); setScreen('card') } catch { setErr(true) }
  }
  return (
    <main data-topic={topic}>
      <header><button className="brand" onClick={() => setScreen('picker')}>Little Thinkers</button>
        <button className="ghost" onClick={() => setScreen('dash')}>Grown-ups</button></header>
      {screen === 'picker' && <section className="card">
        <h1 className="q">What shall we explore?</h1>
        <div className="next">{TOPICS.map((t) => <button key={t.id} className="card pick" data-topic={t.id} onClick={() => start(t.id)}><span className="ph">{t.icon}</span><b>{t.label}</b></button>)}</div>
        {err && <p className="note">Couldn’t start. Check the connection and try again.</p>}
      </section>}
      {screen === 'card' && <CardScreen key={sid} sessionId={sid} onPickTopic={start} onHome={() => setScreen('picker')} />}
      {screen === 'dash' && <Dashboard sessionId={sid} onBack={() => setScreen(sid ? 'card' : 'picker')} />}
      {USING_MOCK && <footer>Demo mode: mock data</footer>}
    </main>
  )
}
