BEGIN;

DO $$
DECLARE
  sid uuid;
  cnt int;
BEGIN
  INSERT INTO sessions (topic) VALUES ('sky-blue') RETURNING id INTO sid;

  INSERT INTO events (session_id, type, card_no, payload)
  VALUES (sid, 'fallback_card_shown', 2, '{"reason":"image"}'::jsonb)
  ON CONFLICT DO NOTHING;

  INSERT INTO events (session_id, type, card_no, payload)
  VALUES (sid, 'fallback_card_shown', 2, '{"reason":"timeout"}'::jsonb)
  ON CONFLICT DO NOTHING;

  SELECT COUNT(*) INTO cnt
  FROM events
  WHERE session_id = sid AND type = 'fallback_card_shown' AND card_no = 2;

  IF cnt <> 1 THEN
    RAISE EXCEPTION 'Expected 1 fallback_card_shown row for session+card, got %', cnt;
  END IF;
END $$;

ROLLBACK;

