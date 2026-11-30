import { useState } from 'react'
import MicButton from './MicButton.jsx'

// r = tilt (deg), y = vertical offset (px). soon = no content yet, shown dimmed and not clickable.
const CARDS = [
  { id: 'clouds-white', label: 'Why are clouds white?', icon: '☁️', size: 'sm', r: -13, y: 40, g: 'linear-gradient(160deg,#2f7f98,#16384f)' },
  { id: 'sky-blue', img: '/cards/blue_sky.jpeg', label: 'Why is the sky blue?', icon: '☀️', size: 'md', r: -6, y: 14, g: 'linear-gradient(160deg,#55b0f2,#1b4f9c)' },
  { id: 'moon-animal', img: '/cards/moon.jpeg', label: 'Invent a moon animal', icon: '🌙', size: 'lg', r: 0, y: -6, g: 'linear-gradient(160deg,#f3c957,#b8741a)' },
  { id: 'rainbow', img: '/cards/rainbow.jpeg', label: 'What is a rainbow?', icon: '🌈', size: 'md', r: 6, y: 14, g: 'linear-gradient(160deg,#3fb58a,#17614f)' },
  { id: 'sea-salty', label: 'Why is the sea salty?', icon: '🌊', size: 'sm', r: 13, y: 40, g: 'linear-gradient(160deg,#2a8fa6,#12405a)' },
]

const LABEL = { 'moon-animal': ['🌙', 'Moon animal'], 'sky-blue': ['☀️', 'Why is the sky blue?'], 'clouds-white': ['☁️', 'Why are clouds white?'], rainbow: ['🌈', 'What is a rainbow?'], 'sea-salty': ['🌊', 'Why is the sea salty?'] }

export default function Picker({ topics, onAsk, asking, msg, canGen, onStart, onDash, err, mock, history = [], onResume, onClear }) {
  const [text, setText] = useState(''); const [open, setOpen] = useState(false)
  const submit = (e) => {
    e.preventDefault()
    if (!asking) onAsk(text)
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
        <ul>{history.map((h) => { const [ic, name] = LABEL[h.topic] || ['✨', h.title || 'My question']
          return <li key={h.sid}><button onClick={() => { setOpen(false); onResume(h) }}><span>{ic}</span><span><b>{name}</b><small>{h.done ? 'Finished' : `Step ${h.step} of 6`}</small></span></button></li> })}</ul>
        {!history.length && <p className="note">Nothing yet. Pick a card to start.</p>}
        {history.length > 0 && <button className="ghost" onClick={onClear}>Clear list</button>}
        <p className="note">Saved on this device only.</p>
      </aside>
      <div className="hero">
        <div className="fan">
          {CARDS.map((c0, i) => { const c = { ...c0, soon: c0.soon || (topics && !topics.includes(c0.id)) }; return (
            <button key={c.id} disabled={c.soon} onClick={() => onStart(c.id)}
              className={`fcard ${c.size} ${c.soon ? 'soon' : ''} ${c.img ? 'has-img' : ''}`}
              style={{ '--r': c.r + 'deg', '--y': c.y + 'px', '--i': i, background: c.img ? `url(${c.img}) center/cover no-repeat, ${c.g}` : c.g }}
              aria-label={c.soon ? c.label + ' (coming soon)' : c.label}>
              <span className="ficon">{c.icon}</span>
              <span className="flabel">{c.label}</span>
              {c.soon && <span className="badge">Soon</span>}
            </button>
          )})}
        </div>
        <h1 className="hero-q">What’s on your mind?</h1>
        <form className="ask" onSubmit={submit}>
          <MicButton />
          <input value={text} onChange={(e) => setText(e.target.value)} disabled={!!asking} placeholder={canGen ? 'Ask me why… like “why is grass green?”' : 'Tap a card, or type moon, sky, sea…'} aria-label="What is on your mind?" maxLength={60} />
          <button className="send" type="submit" disabled={!!asking} aria-label="Go">→</button>
        </form>
        {msg && <p className="hint">{msg}</p>}
        {err && <p className="hint">Couldn’t start. Check the connection and try again.</p>}
      </div>
      {asking && <div className="making" role="status" aria-live="polite">
        <span className="bot scanning">🤖</span>
        <p className="mq">“{asking}”</p>
        <p className="mt">Finding real pictures and building your cards…</p>
        <div className="mcards"><i /><i /><i /></div>
      </div>}
      {mock && <footer>Demo mode: mock data</footer>}
    </div>
  )
}
