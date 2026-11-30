// Local card matching for typed words. Exact short keywords use the hand-written topics; anything else goes to Gemini.
const KW = { moon: 'moon-animal', 'moon animal': 'moon-animal', sky: 'sky-blue', clouds: 'clouds-white', cloud: 'clouds-white', rainbow: 'rainbow', sea: 'sea-salty' }
const norm = (t) => t.toLowerCase().replace(/[^a-z\s]/g, ' ').replace(/\s+/g, ' ').trim()
const LABELS = { 'why is the sky blue': 'sky-blue', 'why are clouds white': 'clouds-white', 'what is a rainbow': 'rainbow', 'why is the sea salty': 'sea-salty', 'invent a moon animal': 'moon-animal' }
export const exactMatch = (t) => { const n = norm(t); return KW[n] || LABELS[n] || null }
export const looseMatch = (t) => { const s = t.toLowerCase(); return /moon|animal/.test(s) ? 'moon-animal' : /cloud/.test(s) ? 'clouds-white' : /rainbow/.test(s) ? 'rainbow' : /sea|salt/.test(s) ? 'sea-salty' : /sky|blue/.test(s) ? 'sky-blue' : null }
