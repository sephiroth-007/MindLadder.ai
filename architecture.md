# Kids Creativity Card Engine: Architecture Plan

A one-day prototype for the CNCF Peshawar hackathon. The child contributes first, clues are always available, and each card opens only after the child acts.

## 1. Decisions locked in

- Two topics: the moon animal (creative) and why the sky is blue (curious question).
- Every topic is exactly 6 steps, followed by a What next? card with 2 to 3 picture choices.
- Input is taps and drawing only. No typing and no voice-to-text in the MVP. A mic button may appear marked Coming soon.
- Locks stay fixed. Each locked card offers 3 shuffled guess chips plus My own idea.
- Clues are optional side cards. They never add steps and never unlock the next card.
- Pictures are fetched from curated sources, never generated.
- Skeleton loading while a card loads, and a prewritten fallback card after 8 seconds.
- Nothing about the child is stored: no names, drawings or recordings.
- This is a prototype. Production would need a model provider that allows child-directed apps, parental consent and a privacy review.

## 2. Repository layout

```
repo/
  backend/    FastAPI: card engine, Gemini client, image fetcher, events
  web/        React + Vite: cards, drawing canvas, skeletons, dashboard
  database/   PostgreSQL schema, migrations, seed data
  content/    Topic JSON: moon-animal.json, sky-blue.json
  deploy/     Dockerfiles, docker-compose, Kubernetes manifests or Helm chart
  docs/       Architecture diagram, demo script
  README.md
```

Your three folders are right. I would add content/ so lessons can be edited without touching code, deploy/ for the CNCF story, and docs/ for the pitch.

## 3. How the pieces talk

Web app ↔ Backend API ↔ PostgreSQL. The backend also calls Gemini (one small call on the drawing) and an image source (Pexels, Wikimedia Commons, NASA). Topic JSON loads at backend startup.

1. Web calls POST /sessions with a topic. Backend creates the session at step 1.
2. Web calls GET /sessions/{id}/card. Backend returns only the current card, never future ones.
3. Child acts. Web calls POST /sessions/{id}/answer. Backend checks the state, logs an event and advances.
4. While the child works, backend prefetches the next card text and image.

## 4. Card engine (state machine)

- State is held on the server: step 1 to 6, then next\_cards, then completed.
- A step advances only on a valid answer: a drawing with enough ink, a chip tap, or an own-idea drawing.
- POST /sessions/{id}/clue returns the next clue (level 1 to 3) and leaves the step unchanged.
- If a child uses all 3 clues and is still stuck, a Let’s find out together button moves to the reveal.
- Chips map to paths deterministically, so there is no free-text classification and Gemini cannot pick a wrong path.

## 5. Backend (backend/)

Modules: api, engine, content, ai, images, events, limits. Endpoints: POST /sessions, GET /sessions/{id}/card, POST /sessions/{id}/answer, POST /sessions/{id}/clue, GET /sessions/{id}/summary, GET /health.

- Gemini is garnish only. One call on the drawing returns {praise, question}. If it is slow, invalid or over the word cap, show a canned line. The flow never depends on it.
- Reading level: every card text field is at most 12 words, checked in code before sending.
- Cost control: API key only in backend env, max 6 Gemini calls per session, a daily global cap, a cheap model, an 8 second timeout, and a cache keyed by topic, step and chip.
- Images: top result from an allowlist, cached, prewarmed for both topics, with a fallback image and a small credit line per card.

## 6. Web app (web/)

- Screens: topic picker, card screen, What next?, simple parent dashboard.
- Components: CardShell with a Step 3 of 6 indicator, DrawingCanvas, GuessChips, CluePanel, SkeletonCard, MicButton (Coming soon), optional ReadAloud using the browser speech API.
- Rules: skeleton shaped like the card, Next disabled while loading, tap targets at least 52px, light and dark themes, only one card on screen.

## 7. Database layer (database/)

PostgreSQL (Supabase or a Render database). No drawings are stored.

```
sessions(id uuid pk, topic text, step int, created_at, completed_at)
events(id bigserial pk, session_id uuid, type text, card_no int, payload jsonb, created_at)
```

Final events: session\_started, card\_viewed, own\_idea\_submitted, guess\_chip\_tapped, clue\_used, session\_completed, fallback\_card\_shown. Dashboard numbers: own ideas vs guesses tapped, clues used, and completion plus fallback count.

## 8. Content bank (content/)

Each topic is a JSON file: id, six steps, and per step the type, text (12 words max), image\_query, chips, clues and path rules.

### Topic 1: Moon animal

1. Draw: Invent an animal that could live on the moon. Chips: Jumper, Glider, Digger, My own idea. Clues: what does it eat, start with a circle, a leg to copy.
2. Features: tap what it has (legs, no nose, fur, wings). The first pick drives steps 3 to 5. The Gemini comment on the drawing appears here.
3. Test: no nose asks Is there air on the moon? Legs asks Which animals walk on two legs? Fur asks if fur is enough for hot days and cold nights. Wings asks if wings work with no air.
4. Discover: a real photo (astronaut with oxygen tank, moon surface) and one short fact. It never says wrong.
5. Fix it: tap to add what the animal needs to the drawing (oxygen tank, springy legs, space coat, rocket boots).
6. Teach the robot: pick the true sentence that explains why, then see a creation card.

Fact table (4 rules): no air, one sixth gravity, extreme heat and cold, wings need air. Image queries: astronaut oxygen tank, moon surface craters.

### Topic 2: Why is the sky blue

1. Guess: Why do you think the sky is blue? Chips: The sea, Paint, The air, My own idea.
2. Yes-and: a line praising the true part of the guess, for example The sea and sky do look alike, so let’s test it.
3. Test: sea asks Is the sky blue over a desert? Paint asks Is the sky always blue? Air asks Does a glass of air look blue? Own idea asks Does the sky stay blue at sunset?
4. Discover: a prism photo. Sunlight hides every color. The child taps the colors they see.
5. Reveal: Blue light bounces around in the air the most, so it reaches us from everywhere.
6. Use it: Why is the sunset red? Chips include The light travels farther, so blue gets lost.

What next: Why are clouds white, What is a rainbow, Moon animal. Image queries: prism sunlight, desert blue sky, sunset red sky.

## 9. Deployment (deploy/)

- Dockerfile for web and backend, and docker-compose for local runs with PostgreSQL.
- Kubernetes (kind or minikube): one deployment and one service each for web and backend, and a Secret for the API keys.
- Optional if time allows: a Helm chart and one Grafana panel of own ideas vs guesses.

## 10. Known weak spots

- Scribble to unlock: the AI comments on the drawing so a scribble becomes a chat. Say the lock proves effort, not creativity.
- Slow or failed API: skeleton, 8 second timeout, fallback cards, and a recorded backup video.
- Claims: say encourages creativity, never guarantees or proves.

## 11. Priorities (about 6 hours)

- Must: content for both topics (45 min), backend state machine (75 min), web cards and canvas (2 h), database and events (15 min).
- Should: Gemini drawing comment and images (30 min), simple dashboard.
- Could: Docker and Kubernetes (30 min), Grafana, Urdu text.
- Finish: rehearse the demo twice and run the kid test (45 min). Cut from the bottom of the list first.

## 12. Demo checklist

- Both topics run end to end on a phone.
- Locks, clues, skeleton and fallback cards all work.
- Seven events appear in the database.
- Backup video recorded and QR code ready.
