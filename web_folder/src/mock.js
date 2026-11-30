// Mock engine so the web can be built before the backend exists. Shapes follow docs/contract.md (proposed).
const T = {
  'moon-animal': [
    { text: 'Invent an animal that could live on the moon.', input: 'chips', chips: ['Jumper', 'Glider', 'Digger'], clues: ['What does it eat?', 'Start with a circle.', 'Give it a leg to copy.'] },
    { text: 'What does your animal have? Tap one.', input: 'chips', chips: ['Legs', 'No nose', 'Fur', 'Wings'], clues: ['Look at your drawing.', 'Count its parts.', 'Pick what stands out.'] },
    { text: 'Is there air on the moon?', input: 'chips', chips: ['Yes', 'No', 'Not sure'], clues: ['Astronauts wear helmets.', 'Can you hear sounds there?', 'Think about breathing.'] },
    { text: 'Astronauts carry oxygen tanks. The moon has no air.', input: 'none' },
    { text: 'Fix it! Add what your animal needs.', input: 'chips', chips: ['Oxygen tank', 'Springy legs', 'Space coat', 'Rocket boots'], clues: ['What was missing?', 'Moon gravity is weak.', 'It gets very hot and cold.'] },
    { text: 'Teach the robot: which sentence is true?', input: 'chips', chips: ['The moon has no air', 'The moon has lots of air', 'The moon is always warm'], clues: ['Remember the oxygen tank.', 'Think of step three.', 'Which one did you learn?'] },
  ],
  'sky-blue': [
    { text: 'Why do you think the sky is blue?', input: 'chips', chips: ['The sea', 'Paint', 'The air'], clues: ['Look up. What do you see?', 'What else is blue?', 'What is all around us?'] },
    { text: 'The sea and sky do look alike. Let’s test it.', input: 'none' },
    { text: 'Is the sky blue over a desert?', input: 'chips', chips: ['Yes', 'No', 'Sometimes'], clues: ['Picture a desert.', 'Is there any sea there?', 'Think of a sunny day.'] },
    { text: 'Sunlight hides every color. Tap the colors you see.', input: 'chips', chips: ['Red', 'Green', 'Blue', 'Yellow'], clues: ['Think of a rainbow.', 'Light splits in a prism.', 'Tap any one.'] },
    { text: 'Blue light bounces around in the air the most.', input: 'none' },
    { text: 'Why is the sunset red?', input: 'chips', chips: ['Light travels farther', 'Sun gets angry', 'Clouds paint it'], clues: ['The sun is low.', 'Light travels farther.', 'Blue gets lost on the way.'] },
  ],
}
const IMG = {
  'moon-animal': ['moon surface craters', 'moon surface craters', 'astronaut oxygen tank', 'astronaut oxygen tank', 'moon surface craters', 'moon surface craters'],
  'sky-blue': ['blue sky clouds', 'blue sky clouds', 'desert blue sky', 'prism sunlight', 'blue sky clouds', 'sunset red sky'],
}
export const IMG_QUERIES = [...new Set([...IMG['moon-animal'], ...IMG['sky-blue']])]
const ICON = { Jumper: '🦘', Glider: '🪂', Digger: '⛏️', Legs: '🦵', 'No nose': '🚫', Fur: '🧶', Wings: '🪽', Yes: '✅', No: '❌', 'Not sure': '🤔', 'Oxygen tank': '🫧', 'Springy legs': '🌀', 'Space coat': '🧥', 'Rocket boots': '🚀', 'The moon has no air': '🌑', 'The moon has lots of air': '💨', 'The moon is always warm': '🔥', Red: '🔴', Green: '🟢', Blue: '🔵', Yellow: '🟡', 'The sea': '🌊', Paint: '🎨', 'The air': '💨', Sometimes: '⛅', 'Light travels farther': '🌅', 'Sun gets angry': '😠', 'Clouds paint it': '☁️' }
const NEXT = [{ id: 'sky-blue', label: 'Why are clouds white?' }, { id: 'sky-blue', label: 'What is a rainbow?' }, { id: 'moon-animal', label: 'Moon animal' }]
const S = {}
const wait = (ms = 350) => new Promise((r) => setTimeout(r, ms))
const shuffle = (a) => [...a].sort(() => Math.random() - 0.5)
export const mockApi = {
  async startSession(topic) { await wait(); const id = 's' + Math.random().toString(36).slice(2); S[id] = { topic, step: 1, clues: 0, own: 0, guess: 0, fb: 0, done: false }; return { session_id: id } },
  async card(id) {
    await wait(); const s = S[id]
    if (s.step > 6) return { kind: 'next_cards', choices: NEXT.map((c) => ({ topic: c.id, label: c.label, image_url: null })) }
    const c = T[s.topic][s.step - 1]
    return { kind: 'step', step: s.step, total: 6, text: c.text, input: c.input, chips: c.chips ? shuffle(c.chips) : [], own_idea: c.input === 'chips', image_url: null, image_query: IMG[s.topic][s.step - 1], chip_icons: ICON, credit: null, clue_count: c.clues ? 3 : 0 }
  },
  async answer(id, b) {
    await wait(200); const s = S[id]
    if (b.type === 'own_idea') s.own++; if (b.type === 'chip') s.guess++
    const praise = b.type === 'own_idea' ? { praise: 'Wow, so creative!', question: 'What made you draw that?' } : null
    s.step++; if (s.step > 6) s.done = true
    return { ok: true, ...(praise || {}) }
  },
  async clue(id) {
    await wait(200); const s = S[id]; s.clues++
    const lvl = Math.min(s.clues, 3); const c = T[s.topic][s.step - 1].clues
    return { level: lvl, text: c[lvl - 1], can_reveal: lvl >= 3 }
  },
  async summary(id) { const s = S[id]; return { own_ideas: s.own, guesses: s.guess, clues_used: s.clues, completed: s.done, fallbacks: s.fb } },
}
