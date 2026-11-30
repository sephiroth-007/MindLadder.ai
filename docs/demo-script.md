# Kids Creativity Card Engine: 2-Minute Demo Script

This prototype **encourages creativity** by asking the child to contribute first before each card unlocks.

## 0:00 – 0:20 | Setup & Topic Picker
- Open the web app (`http://localhost:5173`). Point out the two topics: **Moon animal** (creative) and **Why is the sky blue?** (curious question).
- Note that nothing about the child is stored (no names, no drawings, no recordings).

## 0:20 – 0:55 | Topic 1: Moon animal (Drawing + Clues)
1. Tap **Moon animal** (`Step 1 of 6`).
2. Tap **Clue** once or twice to show side-card hints never add steps or unlock the next card.
3. Draw a quick moon creature on the canvas and tap **Done** (ink threshold enforced on the server).
4. On `Step 2 of 6`, show the friendly one-line Gemini comment on the drawing (with instant canned fallback if offline).
5. Tap a feature (e.g., **No nose**) and walk through the deterministic **Test**, **Discover** (curated NASA photo + credit), **Fix it**, and **Teach the robot** steps to reach **What next?**.

## 0:55 – 1:30 | Topic 2: Why is the sky blue? (Guesses + Fallback)
1. From **What next?**, tap **Why is the sky blue?**.
2. Show the 3 shuffled guess chips plus **My own idea** (`Step 1 of 6`). Tap **The air** (or **My own idea**).
3. Step through **Yes-and**, **Test**, **Discover** (prism colors), **Reveal** (11-word explanation), and **Use it** (sunset).
4. (Fallback drill) Mention or demonstrate the 8-second skeleton/fallback card if the network is slow or disconnected.

## 1:30 – 2:00 | Grown-ups Dashboard & Event Proof
1. Open the **Grown-ups dashboard** (`GET /sessions/{id}/summary` and `v_event_totals`).
2. Show the live counts: **own ideas vs guesses tapped**, **clues used**, **completions**, and **fallbacks**.
3. Run `./database/checks/008_seven_events.sql` in the terminal to show all 7 event types recorded in PostgreSQL.

