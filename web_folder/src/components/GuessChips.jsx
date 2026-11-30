export default function GuessChips({ chips, icons = {}, own = true, wrong = [], disabled, onChip, onOwn }) {
  return (
    <div className="chips">
      {chips.map((c) => <button key={c} className={'chip' + (wrong.includes(c) ? ' wrong' : '')} disabled={disabled || wrong.includes(c)} onClick={() => onChip(c)}>
        {wrong.includes(c) && <span className="ci">🔁</span>}{!wrong.includes(c) && icons[c] && <span className="ci">{icons[c]}</span>}<span>{c}</span></button>)}
      {own && <button className="chip own" disabled={disabled} onClick={onOwn}><span className="ci">✏️</span><span>My own idea</span></button>}
    </div>
  )
}
