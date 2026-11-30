BEGIN;

DO $$
DECLARE
  sid uuid;
  cnt int;
BEGIN
  INSERT INTO sessions (topic) VALUES ('moon-animal') RETURNING id INTO sid;

  -- card_viewed dedupe: second insert with ON CONFLICT DO NOTHING adds no row
  INSERT INTO events (session_id, type, card_no, payload)
  VALUES (sid, 'card_viewed', 1, '{"topic":"moon-animal","card_id":"moon-animal:1"}'::jsonb)
  ON CONFLICT DO NOTHING;

  INSERT INTO events (session_id, type, card_no, payload)
  VALUES (sid, 'card_viewed', 1, '{"topic":"moon-animal","card_id":"moon-animal:1"}'::jsonb)
  ON CONFLICT DO NOTHING;

  SELECT COUNT(*) INTO cnt
  FROM events
  WHERE session_id = sid AND type = 'card_viewed' AND card_no = 1;

  IF cnt <> 1 THEN
    RAISE EXCEPTION 'Expected 1 card_viewed row, got %', cnt;
  END IF;

  -- fallback_card_shown dedupe: second insert with ON CONFLICT DO NOTHING adds no row
  INSERT INTO events (session_id, type, card_no, payload)
  VALUES (sid, 'fallback_card_shown', 1, '{"reason":"image"}'::jsonb)
  ON CONFLICT DO NOTHING;

  INSERT INTO events (session_id, type, card_no, payload)
  VALUES (sid, 'fallback_card_shown', 1, '{"reason":"timeout"}'::jsonb)
  ON CONFLICT DO NOTHING;

  SELECT COUNT(*) INTO cnt
  FROM events
  WHERE session_id = sid AND type = 'fallback_card_shown' AND card_no = 1;

  IF cnt <> 1 THEN
    RAISE EXCEPTION 'Expected 1 fallback_card_shown row, got %', cnt;
  END IF;
END $$;

ROLLBACK;

