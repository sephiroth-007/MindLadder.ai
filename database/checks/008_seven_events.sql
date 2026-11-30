-- Verify all 7 required event types exist in events (run after seed.sh or e2e_demo.py)
DO $$
DECLARE
  expected text[] := ARRAY[
    'session_started',
    'card_viewed',
    'own_idea_submitted',
    'guess_chip_tapped',
    'clue_used',
    'session_completed',
    'fallback_card_shown'
  ];
  t text;
  cnt int;
BEGIN
  FOREACH t IN ARRAY expected LOOP
    SELECT COUNT(*) INTO cnt FROM events WHERE type = t;
    IF cnt < 1 THEN
      RAISE EXCEPTION 'Missing required event type in events table: %', t;
    END IF;
  END LOOP;
END $$;

