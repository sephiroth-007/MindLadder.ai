import { useState } from 'react'
import { useLiveImage } from '../images.js'
export default function CardShell({ step, total, text, imageUrl, imageQuery, credit, icon = '✨', children }) {
  const img = useLiveImage(imageUrl, imageQuery); const [bad, setBad] = useState(false)
  const [speaking, setSpeaking] = useState(false)
  const read = () => {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const u = new SpeechSynthesisUtterance(text); u.onend = () => setSpeaking(false)
    setSpeaking(true); window.speechSynthesis.speak(u)
  }
  const hasImg = img.state !== 'none'
  return (
    <section className="scard">
      {step && <div className="eyebrow pad" aria-label={`Step ${step} of ${total}`}>Step {step} of {total}
        <span className="dots">{Array.from({ length: total }, (_, i) => <i key={i} className={i < step ? 'on' : ''} />)}</span></div>}
      {hasImg && (
        <figure className={`himg ${img.state}`}>
          {img.state === 'ok' && !bad && <img src={img.url} alt="" onError={() => setBad(true)} />}
          {(img.state === 'fail' || bad) && <span className="big">{icon}</span>}
          <div className="scr" /><h1 className="cap">{text}</h1>
          {(img.credit || credit) && img.state === 'ok' && <figcaption>{img.credit || credit}</figcaption>}
        </figure>)}
      <div className="body">
        {!hasImg && <h1 className="q">{text}</h1>}
        {'speechSynthesis' in window && <button className="ghost" onClick={read} aria-pressed={speaking}>🔊 Read to me</button>}
        {children}
      </div>
    </section>
  )
}
