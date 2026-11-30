import { useState } from 'react'
export default function CardShell({ step, total, text, image, credit, children }) {
  const [speaking, setSpeaking] = useState(false)
  const read = () => {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const u = new SpeechSynthesisUtterance(text); u.onend = () => setSpeaking(false)
    setSpeaking(true); window.speechSynthesis.speak(u)
  }
  return (
    <section className="card">
      {step && <div className="eyebrow" aria-label={`Step ${step} of ${total}`}>Step {step} of {total}
        <span className="dots">{Array.from({ length: total }, (_, i) => <i key={i} className={i < step ? 'on' : ''} />)}</span></div>}
      {image && <figure className="pic"><img src={image} alt="" />{credit && <figcaption>{credit}</figcaption>}</figure>}
      <h1 className="q">{text}</h1>
      {'speechSynthesis' in window && <button className="ghost" onClick={read} aria-pressed={speaking}>🔊 Read to me</button>}
      {children}
    </section>
  )
}
