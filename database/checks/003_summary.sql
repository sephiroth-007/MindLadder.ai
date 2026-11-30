BEGIN;

DO $$
DECLARE
  sid uuid;
  r record;
BEGIN
  INSERT INTO sessions (topic, step, path, clue_level, ai_calls, completed_at)
  VALUES ('moon-animal', 7, 'no_nose', 0, 1, now())
  RETURNING id INTO sid;

  INSERT INTO events (session_id, type, card_no, payload) VALUES
    (sid, 'session_started',     NULL, '{"topic":"moon-animal"}'::jsonb),
    (sid, 'card_viewed',         1,    '{"topic":"moon-animal","card_id":"moon-animal:1"}'::jsonb),
    (sid, 'own_idea_submitted',  1,    '{"topic":"moon-animal"}'::jsonb),
    (sid, 'own_idea_submitted',  2,    '{"topic":"moon-animal"}'::jsonb),
    (sid, 'guess_chip_tapped',   3,    '{"chip_id":"no"}'::jsonb),
    (sid, 'clue_used',           3,    '{"level":1}'::jsonb),
    (sid, 'clue_used',           3,    '{"level":2}'::jsonb),
    (sid, 'fallback_card_shown', 4,    '{"reason":"image"}'::jsonb),
    (sid, 'session_completed',   6,    '{"topic":"moon-animal","clues_total":2}'::jsonb);

  SELECT * INTO r FROM v_session_summary WHERE session_id = sid;

  IF r.steps_done <> 6 THEN
    RAISE EXCEPTION 'Expected steps_done=6, got %', r.steps_done;
  END IF;
  IF r.completed IS NOT TRUE THEN
    RAISE EXCEPTION 'Expected completed=true, got %', r.completed;
  END IF;
  IF r.own_ideas <> 2 THEN
    RAISE EXCEPTION 'Expected own_ideas=2, got %', r.own_ideas;
  END IF;
  IF r.guesses_tapped <> 1 THEN
    RAISE EXCEPTION 'Expected guesses_tapped=1, got %', r.guesses_tapped;
  END IF;
  IF r.clues_used <> 2 THEN
    RAISE EXCEPTION 'Expected clues_used=2, got %', r.clues_used;
  END IF;
  IF r.fallbacks <> 1 THEN
    RAISE EXCEPTION 'Expected fallbacks=1, got %', r.fallbacks;
  END IF;
END $$;

ROLLBACK;

