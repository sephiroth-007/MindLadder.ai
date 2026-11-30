import { useEffect, useState } from 'react'
import { api } from '../api.js'
export default function Dashboard({ sessionId, onBack }) {
  const [s, setS] = useState(null)
  useEffect(() => { if (sessionId) api.summary(sessionId).then(setS).catch(() => setS(false)) }, [sessionId])
  const rows = s ? [['Own ideas', s.own_ideas], ['Guesses tapped', s.guesses], ['Clues used', s.clues_used], ['Fallback cards', s.fallbacks], ['Completed', s.completed ? 'Yes' : 'Not yet']] : []
  return (
    <section className="card">
      <h1 className="q">Grown-up corner</h1>
      {s === null && sessionId && <p>Loading…</p>}
      {!sessionId && <p>Play a topic first to see numbers.</p>}
      {s === false && <p>Couldn’t load numbers.</p>}
      <div className="stats">{rows.map(([k, v]) => <div key={k} className="stat"><b>{v}</b><span>{k}</span></div>)}</div>
      <p className="note">This encourages creativity. It does not measure it. Nothing about your child is saved.</p>
      <button className="pill" onClick={onBack}>Back</button>
    </section>
  )
}
