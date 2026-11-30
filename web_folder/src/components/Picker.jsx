import { useState } from 'react'
import MicButton from './MicButton.jsx'

// r = tilt (deg), y = vertical offset (px). soon = no content yet, shown dimmed and not clickable.
const CARDS = [
  { id: 'clouds', label: 'Why are clouds white?', icon: '☁️', soon: true, size: 'sm', r: -13, y: 40, g: 'linear-gradient(160deg,#2f7f98,#16384f)' },
  { id: 'sky-blue', label: 'Why is the sky blue?', icon: '☀️', size: 'md', r: -6, y: 14, g: 'linear-gradient(160deg,#55b0f2,#1b4f9c)' },
  { id: 'moon-animal', label: 'Invent a moon animal', icon: '🌙', size: 'lg', r: 0, y: -6, g: 'linear-gradient(160deg,#f3c957,#b8741a)' },
  { id: 'rainbow', label: 'What is a rainbow?', icon: '🌈', soon: true, size: 'md', r: 6, y: 14, g: 'linear-gradient(160deg,#3fb58a,#17614f)' },
  { id: 'sea', label: 'Why is the sea salty?', icon: '🌊', soon: true, size: 'sm', r: 13, y: 40, g: 'linear-gradient(160deg,#2a8fa6,#12405a)' },
]
// Typed words only pick a card on this device. Nothing typed is sent anywhere.
const match = (t) => { const s = t.toLowerCase(); return /moon|animal/.test(s) ? 'moon-animal' : /sky|blue/.test(s) ? 'sky-blue' : null }

const LABEL = { 'moon-animal': ['🌙', 'Moon animal'], 'sky-blue': ['☀️', 'Why is the sky blue?'] }

export default function Picker({ onStart, onDash, err, mock, history = [], onResume, onClear }) {
  const [text, setText] = useState(''); const [hint, setHint] = useState(''); const [open, setOpen] = useState(false)
  const submit = (e) => {
    e.preventDefault()
    const id = match(text)
    if (id) onStart(id); else setHint('I only know the moon animal and the blue sky for now. Tap a card!')
  }
  return (
    <div className="stage">
      <header className="stage-head">
        <div className="left"><button className="menu" aria-label="Past explorations" onClick={() => setOpen(true)}>☰</button><span className="brand">Little Thinkers</span></div>
        <button className="ghost" onClick={onDash}>Grown-ups</button>
      </header>
      {open && <div className="scrim" onClick={() => setOpen(false)} />}
      <aside className={`drawer ${open ? 'open' : ''}`} aria-hidden={!open}>
        <div className="drawer-top"><b>Past explorations</b><button className="ghost" onClick={() => setOpen(false)} aria-label="Close">✕</button></div>
        <button className="newchat" onClick={() => setOpen(false)}>＋ New exploration</button>
        <ul>{history.map((h) => { const [ic, name] = LABEL[h.topic] || ['✨', h.topic]
          return <li key={h.sid}><button onClick={() => { setOpen(false); onResume(h) }}><span>{ic}</span><span><b>{name}</b><small>{h.done ? 'Finished' : `Step ${h.step} of 6`}</small></span></button></li> })}</ul>
        {!history.length && <p className="note">Nothing yet. Pick a card to start.</p>}
        {history.length > 0 && <button className="ghost" onClick={onClear}>Clear list</button>}
        <p className="note">Saved on this device only.</p>
      </aside>
      <div className="hero">
        <div className="fan">
          {CARDS.map((c, i) => (
            <button key={c.id} disabled={c.soon} onClick={() => onStart(c.id)}
              className={`fcard ${c.size} ${c.soon ? 'soon' : ''}`}
              style={{ '--r': c.r + 'deg', '--y': c.y + 'px', '--i': i, background: c.g }}
              aria-label={c.soon ? c.label + ' (coming soon)' : c.label}>
              <span className="ficon">{c.icon}</span>
              <span className="flabel">{c.label}</span>
              {c.soon && <span className="badge">Soon</span>}
            </button>
          ))}
        </div>
        <h1 className="hero-q">What’s on your mind?</h1>
        <form className="ask" onSubmit={submit}>
          <MicButton />
          <input value={text} onChange={(e) => { setText(e.target.value); setHint('') }} placeholder="Tap a card, or type moon or sky…" aria-label="What is on your mind?" maxLength={60} />
          <button className="send" type="submit" aria-label="Go">→</button>
        </form>
        {hint && <p className="hint">{hint}</p>}
        {err && <p className="hint">Couldn’t start. Check the connection and try again.</p>}
      </div>
      {mock && <footer>Demo mode: mock data</footer>}
    </div>
  )
}
