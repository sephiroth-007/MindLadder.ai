import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react'
export const MIN_INK = 300 // soft gate in UI; backend validates the real number
const PENS = ['#16264a', '#2f9e6b', '#e0a526', '#3b9be0']
const W = 600, H = 450
const DrawingCanvas = forwardRef(function DrawingCanvas({ onInk }, ref) {
  const cv = useRef(null); const last = useRef(null); const inkRef = useRef(0); const stack = useRef([])
  const [ink, setInk] = useState(0); const [pen, setPen] = useState(PENS[0])
  const paper = () => { const x = cv.current.getContext('2d'); x.fillStyle = '#fffaf0'; x.fillRect(0, 0, W, H) }
  useEffect(() => { cv.current.width = W; cv.current.height = H; paper() }, [])
  useImperativeHandle(ref, () => ({
    ink: () => inkRef.current,
    png: () => { const t = document.createElement('canvas'); t.width = 256; t.height = 192; t.getContext('2d').drawImage(cv.current, 0, 0, 256, 192); return t.toDataURL('image/png') }, // thumbnail for the one Gemini call, never stored
  }))
  const pos = (e) => { const r = cv.current.getBoundingClientRect(); return { x: (e.clientX - r.left) * W / r.width, y: (e.clientY - r.top) * H / r.height } }
  const down = (e) => {
    cv.current.setPointerCapture(e.pointerId)
    stack.current.push({ d: cv.current.getContext('2d').getImageData(0, 0, W, H), ink: inkRef.current }); if (stack.current.length > 12) stack.current.shift()
    last.current = pos(e)
  }
  const move = (e) => {
    if (!last.current) return
    const p = pos(e); const x = cv.current.getContext('2d')
    x.lineCap = 'round'; x.lineJoin = 'round'; x.lineWidth = 9; x.strokeStyle = pen
    x.beginPath(); x.moveTo(last.current.x, last.current.y); x.lineTo(p.x, p.y); x.stroke()
    inkRef.current += Math.hypot(p.x - last.current.x, p.y - last.current.y); last.current = p
  }
  const up = () => { if (!last.current) return; last.current = null; setInk(inkRef.current); onInk(inkRef.current) }
  const undo = () => { const s = stack.current.pop(); if (!s) return; cv.current.getContext('2d').putImageData(s.d, 0, 0); inkRef.current = s.ink; setInk(s.ink); onInk(s.ink) }
  const clear = () => { stack.current = []; paper(); inkRef.current = 0; setInk(0); onInk(0) }
  const pct = Math.min(100, ink / MIN_INK * 100)
  return (
    <div className="sketch">
      <canvas ref={cv} className="canvas" onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} />
      <div className="tools">
        <div className="pens">{PENS.map((c) => <button key={c} aria-label="Pen colour" className={`pen ${pen === c ? 'on' : ''}`} style={{ background: c }} onClick={() => setPen(c)} />)}</div>
        <div className="meter" title="Keep drawing!"><i style={{ width: pct + '%' }} /></div>
        <button className="ghost" onClick={undo}>↩️ Undo</button>
        <button className="ghost" onClick={clear}>🧽</button>
      </div>
    </div>
  )
})
export default DrawingCanvas
