// Mock content for 5 topics. Same shape as content/<topic>.json in docs/contract.md, so data-deploy can port it as-is.
// Rules: exactly 6 steps, every text/feedback/clue/chip is 12 words or fewer. Feedback never says "wrong", it teaches.
const YNN = ['Yes', 'No', 'Not sure']
export const TOPICS = {
  'moon-animal': {
    title: 'Invent a moon animal', icon: '🌙',
    steps: [
      { input: 'draw', text: 'Draw an animal that could live on the moon.', image_query: 'moon surface craters', clues: ['Start with a circle.', 'What does it eat up there?', 'Give it legs to copy.'] },
      { input: 'chips', text: 'What does your animal have? Tap one.', image_query: 'moon surface craters', chips: ['Legs', 'No nose', 'Fur', 'Wings'],
        paths: { Legs: 'legs', 'No nose': 'nonose', Fur: 'fur', Wings: 'wings', _own: 'nonose' },
        feedback: { Legs: 'Legs! Great for hopping and walking.', 'No nose': 'No nose! Let’s see if that helps.', Fur: 'Fur! Cozy. Let’s test it.', Wings: 'Wings! Let’s test them on the moon.' },
        clues: ['Look at your drawing.', 'Count its body parts.', 'Pick the one that stands out.'] },
      { input: 'chips', image_query: 'moon surface craters', by_path: {
        legs: { text: 'Is the moon’s pull stronger or weaker than Earth’s?', chips: ['Stronger', 'Weaker', 'The same'], image_query: 'astronaut jumping moon',
          feedback: { Stronger: 'Not quite! The moon pulls less.', Weaker: 'Yes! You could jump six times higher.', 'The same': 'Close! The moon pulls much less.' }, clues: ['Astronauts bounce on the moon.', 'Think of slow-motion jumps.', 'Weaker pull means higher jumps.'] },
        nonose: { text: 'Is there air on the moon?', chips: YNN, image_query: 'astronaut helmet moon',
          feedback: { Yes: 'Not quite! The moon has no air.', No: 'Right! No air means nothing to breathe.', 'Not sure': 'Good thinking! The moon has no air.' }, clues: ['Astronauts wear helmets.', 'Can sound travel there?', 'Think about breathing.'] },
        fur: { text: 'Is fur enough for hot days and cold nights?', chips: YNN, image_query: 'moon surface sunlight',
          feedback: { Yes: 'Hmm! Moon nights freeze, far below zero.', No: 'Right! Moon days scorch and nights freeze.', 'Not sure': 'Moon days scorch and nights freeze.' }, clues: ['The moon has no clouds.', 'Think of a desert night.', 'Days and nights last two weeks.'] },
        wings: { text: 'Can wings work with no air?', chips: YNN, image_query: 'bird wings flying',
          feedback: { Yes: 'Not quite! Wings push on air.', No: 'Right! No air, no flying.', 'Not sure': 'Wings push on air. The moon has none.' }, clues: ['Birds push the air down.', 'What does a wing push on?', 'Is there air on the moon?'] } } },
      { input: 'none', text: 'The moon is very different from Earth.', image_query: 'moon surface craters', by_path: {
        legs: { text: 'Moon gravity is weak, so legs can leap very high!', image_query: 'astronaut jumping moon' },
        nonose: { text: 'The moon has no air. Astronauts carry oxygen tanks.', image_query: 'astronaut oxygen tank' },
        fur: { text: 'The moon burns in sunlight and freezes in shadow.', image_query: 'moon surface sunlight' },
        wings: { text: 'Birds fly by pushing air. The moon has none.', image_query: 'moon surface craters' } } },
      { input: 'chips', text: 'Fix it! Tap what your animal needs.', image_query: 'astronaut oxygen tank', chips: ['Oxygen tank', 'Springy legs', 'Space coat', 'Rocket boots'],
        feedback: { 'Oxygen tank': 'Yes! Animals need air to breathe.', 'Springy legs': 'Smart! Weak gravity makes springs fun.', 'Space coat': 'Smart! It blocks heat and cold.', 'Rocket boots': 'Fun! Rockets work without air.' },
        clues: ['What did your animal lack?', 'Think about air, heat and jumps.', 'Any choice can help.'] },
      { input: 'chips', text: 'Teach the robot: which sentence is true?', image_query: 'earth from moon', own_idea: false, chips: ['The moon has no air', 'The moon is always warm', 'The moon pulls harder'],
        feedback: { 'The moon has no air': 'Yes! You taught the robot well.', 'The moon is always warm': 'Not quite! It scorches, then freezes.', 'The moon pulls harder': 'Not quite! It pulls less than Earth.' },
        clues: ['Remember the oxygen tank.', 'Think about steps three and four.', 'One sentence matches what you learned.'] },
    ],
    learned: { title: 'You invented a moon animal!', image_query: 'moon surface craters', facts: ['The moon has no air to breathe.', 'Moon gravity is much weaker than Earth’s.', 'Days scorch hot. Nights freeze cold.'] },
  },
  'sky-blue': {
    title: 'Why is the sky blue?', icon: '☀️',
    steps: [
      { input: 'chips', text: 'Why do you think the sky is blue?', image_query: 'blue sky clouds', chips: ['The sea', 'Paint', 'The air'], paths: { 'The sea': 'sea', Paint: 'paint', 'The air': 'air', _own: 'paint' },
        feedback: { 'The sea': 'The sea and sky do look alike!', Paint: 'Paint! What a creative idea.', 'The air': 'The air! Interesting guess.' }, clues: ['Look up. What do you see?', 'What else is blue?', 'What is all around us?'] },
      { input: 'none', text: 'Let’s test your idea.', image_query: 'blue sky clouds', by_path: {
        sea: { text: 'The sea and sky do look alike. Let’s test it.' }, paint: { text: 'A painted sky would stay blue forever. Let’s check.' }, air: { text: 'Air is all around us. Let’s test that.' } } },
      { input: 'chips', image_query: 'blue sky clouds', by_path: {
        sea: { text: 'Is the sky blue over a desert?', chips: ['Yes', 'No', 'Sometimes'], image_query: 'desert blue sky',
          feedback: { Yes: 'Yes! No sea there, still blue.', No: 'Look again! Deserts have blue skies.', Sometimes: 'Mostly yes! Deserts have blue skies.' }, clues: ['Picture a desert.', 'Is there any sea there?', 'Think of a sunny day.'] },
        paint: { text: 'Is the sky always blue?', chips: ['Yes', 'No', 'Sometimes'], image_query: 'sunset red sky',
          feedback: { Yes: 'Think of sunset! The sky changes.', No: 'Right! Paint would not change.', Sometimes: 'Good eyes! Paint would not change.' }, clues: ['Think of sunset.', 'What color is dawn?', 'Paint stays the same.'] },
        air: { text: 'Does a glass of air look blue?', chips: YNN, image_query: 'blue sky clouds',
          feedback: { Yes: 'Look closely! A glass of air looks clear.', No: 'Right! Up close, air looks clear.', 'Not sure': 'Air in a glass looks clear.' }, clues: ['Imagine an empty glass.', 'Can you see the air?', 'Close up, air is clear.'] } } },
      { input: 'chips', text: 'Sunlight hides every color. Tap the colors you see.', image_query: 'prism sunlight', own_idea: false, chips: ['Red', 'Green', 'Blue', 'Yellow'],
        feedback: { Red: 'Red is hiding in sunlight!', Green: 'Green is hiding in sunlight!', Blue: 'Blue is hiding in sunlight!', Yellow: 'Yellow is hiding in sunlight!' }, clues: ['Think of a rainbow.', 'A prism splits light.', 'Any color you tap is there.'] },
      { input: 'none', text: 'Blue light bounces around in the air the most.', image_query: 'blue sky' },
      { input: 'chips', text: 'Why is the sunset red?', image_query: 'sunset red sky', own_idea: false, chips: ['Blue gets lost on the way', 'The sun turns red', 'Clouds paint it'],
        feedback: { 'Blue gets lost on the way': 'Yes! You used what you learned!', 'The sun turns red': 'Close! Long paths lose the blue.', 'Clouds paint it': 'Close! Long paths lose the blue light.' }, clues: ['The sun is low at sunset.', 'Light travels farther then.', 'Blue bounces away first.'] },
    ],
    learned: { title: 'You solved the sky!', image_query: 'blue sky', facts: ['Sunlight hides every color.', 'Air bounces blue light everywhere.', 'At sunset, blue gets lost. Red stays.'] },
  },
  'clouds-white': {
    title: 'Why are clouds white?', icon: '☁️',
    steps: [
      { input: 'chips', text: 'Why do you think clouds are white?', image_query: 'white cumulus clouds', chips: ['Cotton', 'Snow', 'Water drops'], paths: { Cotton: 'cotton', Snow: 'snow', 'Water drops': 'water', _own: 'water' },
        feedback: { Cotton: 'Fluffy like cotton! Let’s test it.', Snow: 'Snow is white, too! Let’s test it.', 'Water drops': 'Water drops! Smart guess.' }, clues: ['Look at a cloud.', 'Are clouds heavy or light?', 'Think of rain.'] },
      { input: 'none', text: 'Let’s test your idea.', image_query: 'white cumulus clouds', by_path: {
        cotton: { text: 'Clouds do look fluffy like cotton. Let’s test it.' }, snow: { text: 'Snow is white and cold. Let’s test it.' }, water: { text: 'Clouds hold tiny water drops. Let’s test it.' } } },
      { input: 'chips', image_query: 'white cumulus clouds', by_path: {
        cotton: { text: 'Could real cotton float high in the sky?', chips: YNN, image_query: 'cotton balls',
          feedback: { Yes: 'Not quite! Cotton would fall down.', No: 'Right! Clouds are not cotton.', 'Not sure': 'Cotton would fall. Clouds float.' }, clues: ['Drop cotton. What happens?', 'Is cotton heavy?', 'Clouds stay up.'] },
        snow: { text: 'Does snow fall from every white cloud?', chips: YNN, image_query: 'snow falling',
          feedback: { Yes: 'Not quite! Most white clouds hold water drops.', No: 'Right! Most are tiny water drops.', 'Not sure': 'Most clouds hold tiny water drops.' }, clues: ['Is it snowing on sunny days?', 'Think of a warm sky.', 'Most clouds are warm.'] },
        water: { text: 'Is fog a cloud touching the ground?', chips: YNN, image_query: 'fog morning',
          feedback: { Yes: 'Yes! Fog is made of tiny water drops.', No: 'Surprise! Fog is a cloud on the ground.', 'Not sure': 'Yes, fog is a cloud on the ground.' }, clues: ['Walk in fog. Feel damp?', 'Fog is white, too.', 'Clouds and fog match.'] } } },
      { input: 'chips', text: 'Rain clouds look gray. What is different about them?', image_query: 'dark rain clouds', own_idea: false, chips: ['They are thicker', 'They are dirty', 'They are hungry'],
        feedback: { 'They are thicker': 'Yes! Thick clouds block the sunlight.', 'They are dirty': 'Not dirt! Thick clouds block sunlight.', 'They are hungry': 'Ha! No. Thick clouds block sunlight.' }, clues: ['Which cloud lets light through?', 'Thick things make shadows.', 'Gray means less light.'] },
      { input: 'none', text: 'Tiny drops scatter every color of light. Together: white!', image_query: 'white cumulus clouds' },
      { input: 'chips', text: 'Which cloud will probably bring rain?', image_query: 'dark rain clouds', own_idea: false, chips: ['The thick gray one', 'The thin white one', 'The tiny wispy one'],
        feedback: { 'The thick gray one': 'Yes! Thick clouds hold lots of water.', 'The thin white one': 'Not quite! Thin clouds hold little water.', 'The tiny wispy one': 'Not quite! Wispy clouds hold little water.' }, clues: ['Which one is darkest?', 'Rain needs lots of water.', 'Thick clouds hold more.'] },
    ],
    learned: { title: 'You explored clouds!', image_query: 'white cumulus clouds', facts: ['Clouds are tiny floating water drops.', 'Drops scatter all colors, so clouds look white.', 'Thick clouds block light and look gray.'] },
  },
  rainbow: {
    title: 'What is a rainbow?', icon: '🌈',
    steps: [
      { input: 'chips', text: 'What do you think makes a rainbow?', image_query: 'rainbow sky', chips: ['Rain and sun', 'Magic paint', 'Colorful clouds'], paths: { 'Rain and sun': 'rain', 'Magic paint': 'paint', 'Colorful clouds': 'clouds', _own: 'rain' },
        feedback: { 'Rain and sun': 'Rain and sun! Smart. Let’s test it.', 'Magic paint': 'Magic paint! Fun idea. Let’s test it.', 'Colorful clouds': 'Colorful clouds! Let’s test that.' }, clues: ['When did you last see one?', 'Was it raining?', 'Was the sun out?'] },
      { input: 'none', text: 'Let’s test your idea.', image_query: 'rainbow sky', by_path: {
        rain: { text: 'You need both rain and sun. Let’s see why.' }, paint: { text: 'Magic paint would be fun. Let’s check the clues.' }, clouds: { text: 'Clouds are nearby. Good eye! Let’s test it.' } } },
      { input: 'chips', image_query: 'rainbow sky', by_path: {
        rain: { text: 'Can a garden hose make a rainbow?', chips: YNN, image_query: 'garden hose rainbow',
          feedback: { Yes: 'Yes! Spray water with the sun behind you.', No: 'Try it! Spray water, sun behind you.', 'Not sure': 'Try it! Spray water, sun behind you.' }, clues: ['Water makes tiny drops.', 'Light must shine through.', 'Stand with the sun behind you.'] },
        paint: { text: 'Does a rainbow stay in one place?', chips: YNN, image_query: 'rainbow sky',
          feedback: { Yes: 'Walk sideways! The rainbow moves with you.', No: 'Right! It moves when you move.', 'Not sure': 'Try walking! The rainbow moves with you.' }, clues: ['Paint stays still.', 'Does the rainbow follow you?', 'Light changes with your view.'] },
        clouds: { text: 'Do rainbows show up on days without any rain?', chips: YNN, image_query: 'rain shower sun',
          feedback: { Yes: 'Not quite! Rainbows need water drops.', No: 'Right! Water drops are needed.', 'Not sure': 'Rainbows need water drops in the air.' }, clues: ['Think of a dry day.', 'What falls in a shower?', 'Drops are the key.'] } } },
      { input: 'chips', text: 'Which color sits on top of a rainbow?', image_query: 'rainbow sky', own_idea: false, chips: ['Red', 'Blue', 'Yellow', 'Green'],
        feedback: { Red: 'Yes! Red is always on the top edge.', Blue: 'Close! Red sits on the outside top.', Yellow: 'Close! Red sits on the outside top.', Green: 'Close! Red sits on the outside top.' }, clues: ['Think of a rainbow picture.', 'The warm color is up.', 'It rhymes with bed.'] },
      { input: 'none', text: 'Raindrops bend sunlight and split it into colors.', image_query: 'double rainbow' },
      { input: 'chips', text: 'Where must the sun be to see a rainbow?', image_query: 'rainbow over field', own_idea: false, chips: ['Behind you', 'In front of you', 'Right above you'],
        feedback: { 'Behind you': 'Yes! Sun behind you, rain in front.', 'In front of you': 'Almost! Turn around: the sun is behind you.', 'Right above you': 'Almost! The sun is behind you.' }, clues: ['Look at your shadow.', 'Your shadow points at the rainbow.', 'Sun behind, rain ahead.'] },
    ],
    learned: { title: 'You explored rainbows!', image_query: 'rainbow sky', facts: ['Sunlight shines through raindrops.', 'Drops bend and split light into colors.', 'Rainbows appear with the sun behind you.'] },
  },
  'sea-salty': {
    title: 'Why is the sea salty?', icon: '🌊',
    steps: [
      { input: 'chips', text: 'Why do you think the sea is salty?', image_query: 'ocean waves', chips: ['Someone added salt', 'Fish make it', 'Rivers carry salt'], paths: { 'Someone added salt': 'added', 'Fish make it': 'fish', 'Rivers carry salt': 'rivers', _own: 'rivers' },
        feedback: { 'Someone added salt': 'A giant salt shaker! Let’s test it.', 'Fish make it': 'Fish! Interesting. Let’s test it.', 'Rivers carry salt': 'Rivers! Smart idea. Let’s test it.' }, clues: ['Have you tasted sea water?', 'Where does water come from?', 'Think of rivers and rain.'] },
      { input: 'none', text: 'Let’s test your idea.', image_query: 'ocean waves', by_path: {
        added: { text: 'Nobody has a shaker that big. Let’s explore.' }, fish: { text: 'Fish live there, but do they make salt?' }, rivers: { text: 'Rivers do flow into the sea. Good guess!' } } },
      { input: 'chips', image_query: 'ocean waves', by_path: {
        added: { text: 'Does river water taste salty like the sea?', chips: YNN, image_query: 'river flowing',
          feedback: { Yes: 'Not quite! Rivers are fresh.', No: 'Right! Rivers are fresh. So where is sea salt from?', 'Not sure': 'Rivers are fresh. So where does sea salt come from?' }, clues: ['Have you tasted river water?', 'Rivers feel fresh.', 'Salt must come from elsewhere.'] },
        fish: { text: 'Do lakes full of fish taste salty?', chips: YNN, image_query: 'lake fish',
          feedback: { Yes: 'Not quite! Fish lakes are fresh.', No: 'Right! Fish do not make salt.', 'Not sure': 'Fish lakes taste fresh, not salty.' }, clues: ['Think of a fishing lake.', 'Is it salty to drink?', 'Fish live in fresh water, too.'] },
        rivers: { text: 'Do rocks hold tiny bits of salt?', chips: YNN, image_query: 'rocky river',
          feedback: { Yes: 'Yes! Rain washes tiny salts out of rocks.', No: 'Surprise! Rocks hold tiny salts.', 'Not sure': 'Yes! Rocks hold tiny bits of salt.' }, clues: ['Rain falls on rocks.', 'Rain trickles into rivers.', 'Rivers run to the sea.'] } } },
      { input: 'chips', text: 'Sea water dries in the sun. What is left?', image_query: 'salt flats', own_idea: false, chips: ['Salt is left behind', 'Everything disappears', 'It turns into sand'],
        feedback: { 'Salt is left behind': 'Yes! Water dries away, salt stays.', 'Everything disappears': 'Not quite! The salt stays behind.', 'It turns into sand': 'Not quite! The salt stays behind.' }, clues: ['Water floats away as vapor.', 'What cannot float away?', 'Look at the salt pans.'] },
      { input: 'none', text: 'Rivers carry tiny salts to the sea. Water dries, salt stays.', image_query: 'river flowing into sea' },
      { input: 'chips', text: 'Why do we float easier in the sea?', image_query: 'ocean waves', own_idea: false, chips: ['Salty water is heavier', 'Fish hold us up', 'Waves push us up'],
        feedback: { 'Salty water is heavier': 'Yes! Salty water pushes up harder.', 'Fish hold us up': 'Ha! No. Salty water pushes up harder.', 'Waves push us up': 'Close! Salty water pushes up harder.' }, clues: ['Salt makes water heavier.', 'Heavier water pushes up more.', 'Think of the Dead Sea.'] },
    ],
    learned: { title: 'You explored the sea!', image_query: 'ocean waves', facts: ['Rain washes tiny salts from rocks.', 'Rivers carry the salts to the sea.', 'Water dries away, but salt stays.'] },
  },
}
// Right answers for quiz steps. A wrong tap keeps the same step (retry); after 2 wrong taps the app reveals the answer.
// Steps without an entry (drawing, "tap what you see", "Fix it") accept any choice. "Not sure" never counts as wrong.
// Shape for content/*.json: step.correct (array of chip labels) or step.by_path[path].correct.
const CORRECT = {
  'moon-animal': { 3: { legs: ['Weaker'], nonose: ['No'], fur: ['No'], wings: ['No'] }, 6: ['The moon has no air'] },
  'sky-blue': { 3: { sea: ['Yes', 'Sometimes'], paint: ['No', 'Sometimes'], air: ['No'] }, 6: ['Blue gets lost on the way'] },
  'clouds-white': { 3: { cotton: ['No'], snow: ['No'], water: ['Yes'] }, 4: ['They are thicker'], 6: ['The thick gray one'] },
  rainbow: { 3: { rain: ['Yes'], paint: ['No'], clouds: ['No'] }, 4: ['Red'], 6: ['Behind you'] },
  'sea-salty': { 3: { added: ['No'], fish: ['No'], rivers: ['Yes'] }, 4: ['Salt is left behind'], 6: ['Salty water is heavier'] },
}
for (const [t, steps] of Object.entries(CORRECT)) for (const [n, c] of Object.entries(steps)) {
  const st = TOPICS[t].steps[n - 1]
  if (Array.isArray(c)) st.correct = c
  else for (const [path, arr] of Object.entries(c)) st.by_path[path].correct = arr
}
export const registerTopic = (id, t) => { TOPICS[id] = t } // runtime topics from Gemini
export const ORDER = ['clouds-white', 'sky-blue', 'moon-animal', 'rainbow', 'sea-salty']
export const topicQueries = (t) => {
  const out = new Set(); const add = (o) => o?.image_query && out.add(o.image_query)
  TOPICS[t].steps.forEach((s) => { add(s); Object.values(s.by_path || {}).forEach(add) }); add(TOPICS[t].learned)
  return [...out]
}
