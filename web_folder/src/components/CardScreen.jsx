import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import CardShell from './CardShell.jsx'
import SkeletonCard from './SkeletonCard.jsx'
import GuessChips from './GuessChips.jsx'
import CluePanel from './CluePanel.jsx'
import MicButton from './MicButton.jsx'
import DrawingCanvas, { MIN_INK } from './DrawingCanvas.jsx'

const FALLBACK = { kind: 'fallback', text: 'Hmm, that took a while. Let’s try again!' }
const TIMEOUT_MS = 8000

export default function CardScreen({ sessionId, onPickTopic, onHome, onProgress }) {
  const [card, setCard] = useState(null); const [busy, setBusy] = useState(true)
  const [mode, setMode] = useState('chips'); const [ink, setInk] = useState(0); const [praise, setPraise] = useState(null); const [wrong, setWrong] = useState([])
  const prog = useRef(onProgress); prog.current = onProgress
  const canvas = useRef(null); const reqId = useRef(0)

  const load = useCallback(async () => {
    const my = ++reqId.current; setBusy(true); setMode('chips'); setInk(0); setWrong([])
    const timer = setTimeout(() => { if (my === reqId.current) { reqId.current++; setCard(FALLBACK); setBusy(false); api.fallback?.(sessionId) } }, TIMEOUT_MS)
    try { const c = await api.card(sessionId); if (my === reqId.current) { setCard(c); setBusy(false); prog.current?.(c) } }
    catch { if (my === reqId.current) { setCard(FALLBACK); setBusy(false); api.fallback?.(sessionId, 'ai') } }
    finally { clearTimeout(timer) }
  }, [sessionId])
  useEffect(() => { load() }, [load])

  const send = async (body) => {
    setBusy(true)
    try {
      const r = await api.answer(sessionId, body); setPraise(r.praise ? r : null)
      if (r.retry) { setWrong((w) => [...w, r.wrong_chip || body.chip]); setBusy(false); return } // wrong pick: same step, try again
    } catch { /* card reload will show state */ }
    await load()
  }
  const [scan, setScan] = useState(false)
  const sendDrawing = async (type) => { setScan(true); await send({ type, ink: Math.round(canvas.current.ink()), drawing_png: canvas.current.png() }); setScan(false) }

  if (!card || (busy && card.kind !== 'fallback' && !card.text)) return <SkeletonCard />
  if (busy && !card) return <SkeletonCard />
  if (card.kind === 'fallback') return <CardShell text={card.text}><button className="pill" onClick={load}>Try again</button></CardShell>
  if (card.kind === 'next_cards') return (
    <>
      {praise && <p className="buddy"><span className="bot">🤖</span><span className="bub">{praise.praise} {praise.question}</span></p>}
      <CardShell text={card.learned?.title || 'Great job!'} imageQuery={card.learned?.image_query}>
        {card.learned && <ul className="learned">{card.learned.facts.map((f) => <li key={f}><span>✔</span>{f}</li>)}</ul>}
        <h2 className="next-h">What next?</h2>
        <div className="next">{card.choices.map((c, i) => <button key={i} className="card pick" onClick={() => onPickTopic(c.topic)}>
          {c.image_url ? <img src={c.image_url} alt="" /> : <span className="ph">{c.icon || '✨'}</span>}<b>{c.label}</b></button>)}</div>
        <button className="ghost" onClick={onHome}>Home</button>
      </CardShell>
    </>
  )

  const drawing = card.input === 'draw' || mode === 'draw'
  const ready = ink >= MIN_INK
  return (
    <>
      {busy && <div className="loadbar" />}
      {scan && <p className="buddy"><span className="bot scanning">🤖</span><span className="bub">Let me look at your drawing…</span></p>}
      {praise && !scan && <p className="buddy"><span className="bot">🤖</span><span className="bub">{praise.praise} {praise.question}</span></p>}
      <CardShell step={card.step} total={card.total} text={card.text} imageUrl={card.image_url} imageQuery={card.image_query} credit={card.credit}>
        {drawing && <>
          <DrawingCanvas ref={canvas} onInk={setInk} />
          <button className="pill" disabled={busy || !ready} onClick={() => sendDrawing(card.input === 'draw' ? 'drawing' : 'own_idea')}>Done!</button>
          {card.input !== 'draw' && <button className="ghost" onClick={() => setMode('chips')}>Back to choices</button>}
        </>}
        {!drawing && card.input === 'chips' && <GuessChips chips={card.chips} icons={card.chip_icons} own={card.own_idea} wrong={wrong} disabled={busy}
          onChip={(c) => send({ type: 'chip', chip: c })} onOwn={() => setMode('draw')} />}
        {!drawing && card.input === 'none' && <button className="pill" disabled={busy} onClick={() => send({ type: 'continue' })}>Got it</button>}
        <CluePanel key={card.step} available={card.clue_count > 0} disabled={busy}
          onClue={() => api.clue(sessionId)} onReveal={() => send({ type: 'reveal' })} />
        <MicButton />
      </CardShell>
    </>
  )
}
