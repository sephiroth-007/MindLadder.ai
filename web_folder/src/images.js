// Live image fetch from an allowlist (NASA Image Library, Wikimedia Commons). Nothing is downloaded or stored.
// Temporary: once the backend returns image_url, this is only used when image_url is null.
import { useEffect, useState } from 'react'
const cache = new Map()
const strip = (h = '') => h.replace(/<[^>]*>/g, '').trim()
const OK = /\.(jpe?g|png|webp)(\?|$)/i
async function getJson(u, ms = 5000) {
  const c = new AbortController(); const t = setTimeout(() => c.abort(), ms)
  try { const r = await fetch(u, { signal: c.signal }); if (!r.ok) throw new Error('http'); return await r.json() } finally { clearTimeout(t) }
}
async function nasa(q) {
  const j = await getJson(`https://images-api.nasa.gov/search?media_type=image&q=${encodeURIComponent(q)}`)
  for (const it of j.collection?.items || []) { const l = it.links?.[0]?.href; if (l && OK.test(l)) return { url: l, credit: 'Image: NASA' } }
  return null
}
async function commons(q) {
  const u = `https://commons.wikimedia.org/w/api.php?action=query&format=json&origin=*&generator=search&gsrnamespace=6&gsrlimit=8&gsrsearch=${encodeURIComponent(q + ' filetype:bitmap')}&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=900`
  const j = await getJson(u)
  const pages = Object.values(j.query?.pages || {}).sort((a, b) => a.index - b.index)
  for (const p of pages) {
    const ii = p.imageinfo?.[0]; const url = ii?.thumburl || ii?.url
    if (url && OK.test(url)) { const m = ii.extmetadata || {}; return { url, credit: `Photo: ${strip(m.Artist?.value).slice(0, 36) || 'Wikimedia Commons'} · ${m.LicenseShortName?.value || 'CC'}` } }
  }
  return null
}
export function fetchImage(q) {
  if (cache.has(q)) return cache.get(q)
  const space = /moon|astronaut|space|crater/i.test(q)
  const p = (async () => { try { return (space && (await nasa(q))) || (await commons(q)) } catch { try { return await commons(q) } catch { return null } } })()
  cache.set(q, p); return p
}
export const prewarm = (qs) => qs.forEach(fetchImage)
export function useLiveImage(url, query) {
  const init = url ? { state: 'ok', url } : query ? { state: 'loading' } : { state: 'none' }
  const [s, setS] = useState(init)
  useEffect(() => {
    let live = true
    if (url) { setS({ state: 'ok', url }); return }
    if (!query) { setS({ state: 'none' }); return }
    setS({ state: 'loading' })
    fetchImage(query).then((r) => { if (live) setS(r ? { state: 'ok', ...r } : { state: 'fail' }) })
    return () => { live = false }
  }, [url, query])
  return s
}
