// Mock engine so the web can be built before the backend exists. Shapes follow docs/contract.md.
import { TOPICS, ORDER } from './mockContent.js'
import { commentOnDrawing } from './gemini.js'
const ICON = { Jumper: '🦘', Legs: '🦵', 'No nose': '🚫', Fur: '🧶', Wings: '🪽', Yes: '✅', No: '❌', 'Not sure': '🤔', Sometimes: '⛅', Stronger: '💪', Weaker: '🪶', 'The same': '🟰',
  'Oxygen tank': '🫧', 'Springy legs': '🌀', 'Space coat': '🧥', 'Rocket boots': '🚀', 'The moon has no air': '🌑', 'The moon is always warm': '🔥', 'The moon pulls harder': '🧲',
  Red: '🔴', Green: '🟢', Blue: '🔵', Yellow: '🟡', 'The sea': '🌊', Paint: '🎨', 'The air': '💨', 'Blue gets lost on the way': '🌅', 'The sun turns red': '☀️', 'Clouds paint it': '☁️',
  Cotton: '🧶', Snow: '❄️', 'Water drops': '💧', 'They are thicker': '🌫️', 'They are dirty': '🧼', 'They are hungry': '😋', 'The thick gray one': '🌧️', 'The thin white one': '🤍', 'The tiny wispy one': '🪶',
  'Rain and sun': '🌦️', 'Magic paint': '🪄', 'Colorful clouds': '🌈', 'Behind you': '🔙', 'In front of you': '👀', 'Right above you': '⬆️',
  'Someone added salt': '🧂', 'Fish make it': '🐟', 'Rivers carry salt': '🏞️', 'Salt is left behind': '🧂', 'Everything disappears': '💨', 'It turns into sand': '🏖️', 'Salty water is heavier': '⚖️', 'Fish hold us up': '🐠', 'Waves push us up': '🌊' }
const S = {}
const wait = (ms = 350) => new Promise((r) => setTimeout(r, ms))
const shuffle = (a) => [...a].sort(() => Math.random() - 0.5)
const view = (s) => { const st = TOPICS[s.topic].steps[s.step - 1]; return { ...st, ...(st.by_path?.[s.path] || {}) } }
const nextChoices = (t) => { const i = Math.max(ORDER.indexOf(t), -1) < 0 ? 4 : ORDER.indexOf(t); return [1, 2, 3].map((k) => ORDER[(i + k) % ORDER.length]).map((id) => ({ topic: id, label: TOPICS[id].title, icon: TOPICS[id].icon, image_url: null })) }
export const mockApi = {
  async startSession(topic) { await wait(); const id = 's' + Math.random().toString(36).slice(2); S[id] = { topic, step: 1, path: null, clues: 0, own: 0, guess: 0, fb: 0, tries: 0, ai: 0, done: false }; return { session_id: id } },
  async card(id) {
    await wait(); const s = S[id]; if (!s) throw new Error('404')
    if (s.step > 6) return { kind: 'next_cards', learned: TOPICS[s.topic].learned, choices: nextChoices(s.topic) }
    const v = view(s)
    return { kind: 'step', step: s.step, total: 6, text: v.text, input: v.input, chips: v.chips ? shuffle(v.chips) : [], own_idea: v.own_idea ?? v.input === 'chips',
      image_url: null, image_query: v.image_query, chip_icons: { ...ICON, ...(TOPICS[s.topic].icons || {}) }, credit: null, clue_count: v.clues ? 3 : 0 }
  },
  async answer(id, b) {
    await wait(200); const s = S[id]; const v = view(s); let out = { ok: true }
    if (b.type === 'chip' && v.correct) {
      s.guess++
      if (!v.correct.includes(b.chip) && b.chip !== 'Not sure') {
        if (++s.tries < 2) return { ok: true, correct: false, retry: true, wrong_chip: b.chip, praise: v.feedback?.[b.chip] || 'Not quite!', question: 'Try another one!' }
        out = { ok: true, correct: false, retry: false, praise: v.feedback?.[v.correct[0]] || 'Here is the answer.', question: 'Let’s find out together!' }
      } else if (v.feedback?.[b.chip]) out.praise = v.feedback[b.chip]
    } else if (b.type === 'chip') { s.guess++; if (v.paths && !s.path) s.path = v.paths[b.chip]; if (v.feedback?.[b.chip]) out.praise = v.feedback[b.chip] }
    if (b.type === 'own_idea' || b.type === 'drawing') {
      if (b.type === 'own_idea') { s.own++; if (v.paths && !s.path) s.path = v.paths._own }
      out = b.type === 'own_idea' ? { ok: true, praise: 'What a clever idea!', question: 'How does it help?' } : { ok: true, praise: 'I love your moon creature!', question: 'What does it eat up there?' }
      if (s.ai < 2) { s.ai++; const g = await commentOnDrawing(b.drawing_png, TOPICS[s.topic].title); if (g) out = { ok: true, ...g } } // Gemini garnish, max 2 per session
    }
    s.step++; s.tries = 0; if (s.step > 6) s.done = true
    return out
  },
  async clue(id) { await wait(200); const s = S[id]; s.clues++; const lvl = Math.min(s.clues, 3); return { level: lvl, text: view(s).clues[lvl - 1], can_reveal: lvl >= 3 } },
  async summary(id) { const s = S[id]; return { own_ideas: s.own, guesses: s.guess, clues_used: s.clues, completed: s.done, fallbacks: s.fb } },
}
