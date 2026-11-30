import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react'
export const MIN_INK = 300 // px of stroke length; soft gate in UI. Backend validates the real number.
const DrawingCanvas = forwardRef(function DrawingCanvas({ onInk }, ref) {
  const cv = useRef(null); const last = useRef(null); const [ink, setInk] = useState(0); const inkRef = useRef(0)
  useEffect(() => { const c = cv.current; c.width = 600; c.height = 450 }, [])
  useImperativeHandle(ref, () => ({
    ink: () => inkRef.current,
    png: () => { // small thumbnail for the one Gemini call; never stored
      const t = document.createElement('canvas'); t.width = 256; t.height = 192
      const x = t.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, 256, 192); x.drawImage(cv.current, 0, 0, 256, 192)
      return t.toDataURL('image/png')
    },
  }))
  const pos = (e) => { const r = cv.current.getBoundingClientRect(); return { x: (e.clientX - r.left) * 600 / r.width, y: (e.clientY - r.top) * 450 / r.height } }
  const down = (e) => { cv.current.setPointerCapture(e.pointerId); last.current = pos(e) }
  const move = (e) => {
    if (!last.current) return
    const p = pos(e); const x = cv.current.getContext('2d')
    x.lineCap = 'round'; x.lineWidth = 8; x.strokeStyle = '#16264a'
    x.beginPath(); x.moveTo(last.current.x, last.current.y); x.lineTo(p.x, p.y); x.stroke()
    inkRef.current += Math.hypot(p.x - last.current.x, p.y - last.current.y); last.current = p
  }
  const up = () => { last.current = null; setInk(inkRef.current); onInk(inkRef.current) }
  const clear = () => { cv.current.getContext('2d').clearRect(0, 0, 600, 450); inkRef.current = 0; setInk(0); onInk(0) }
  return (
    <div className="canvas-wrap">
      <canvas ref={cv} className="canvas" onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} />
      <div className="bar"><div className="meter"><i style={{ width: Math.min(100, ink / MIN_INK * 100) + '%' }} /></div>
        <button className="ghost" onClick={clear}>🧽 Start over</button></div>
    </div>
  )
})
export default DrawingCanvas
