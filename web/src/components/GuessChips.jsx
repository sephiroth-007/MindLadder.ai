export default function GuessChips({ chips, own = true, disabled, onChip, onOwn }) {
  return (
    <div className="chips">
      {chips.map((c) => <button key={c} className="chip" disabled={disabled} onClick={() => onChip(c)}>{c}</button>)}
      {own && <button className="chip own" disabled={disabled} onClick={onOwn}>✏️ My own idea</button>}
    </div>
  )
}
