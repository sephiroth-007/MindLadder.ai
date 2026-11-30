import { useState } from 'react'
export default function CluePanel({ available, onClue, onReveal, disabled }) {
  const [clues, setClues] = useState([]); const [canReveal, setCanReveal] = useState(false); const [busy, setBusy] = useState(false)
  if (!available) return null
  const ask = async () => {
    setBusy(true)
    try { const r = await onClue(); setClues((c) => [...c, r.text]); setCanReveal(!!r.can_reveal) } finally { setBusy(false) }
  }
  return (
    <aside className="clues">
      {clues.map((t, i) => <p key={i} className="clue">💡 {t}</p>)}
      {canReveal
        ? <button className="pill soft" disabled={disabled} onClick={onReveal}>Let’s find out together</button>
        : <button className="ghost" disabled={disabled || busy} onClick={ask}>💡 Need a clue?</button>}
    </aside>
  )
}
