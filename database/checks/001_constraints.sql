BEGIN;

DO $$
DECLARE
  sid uuid;
BEGIN
  -- 1. Unknown topic
  BEGIN
    INSERT INTO sessions (topic) VALUES ('unknown-topic');
    RAISE EXCEPTION 'Expected check_violation for unknown topic';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- 2. Step 0
  BEGIN
    INSERT INTO sessions (topic, step) VALUES ('moon-animal', 0);
    RAISE EXCEPTION 'Expected check_violation for step 0';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- 3. Step 8
  BEGIN
    INSERT INTO sessions (topic, step) VALUES ('moon-animal', 8);
    RAISE EXCEPTION 'Expected check_violation for step 8';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- 4. clue_level 4
  BEGIN
    INSERT INTO sessions (topic, clue_level) VALUES ('moon-animal', 4);
    RAISE EXCEPTION 'Expected check_violation for clue_level 4';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- 5. ai_calls 7
  BEGIN
    INSERT INTO sessions (topic, ai_calls) VALUES ('moon-animal', 7);
    RAISE EXCEPTION 'Expected check_violation for ai_calls 7';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- Create a valid session for event constraint checks
  INSERT INTO sessions (topic) VALUES ('moon-animal') RETURNING id INTO sid;

  -- 6. Unknown event type
  BEGIN
    INSERT INTO events (session_id, type) VALUES (sid, 'unknown_event');
    RAISE EXCEPTION 'Expected check_violation for unknown event type';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- 7. Non-object payload
  BEGIN
    INSERT INTO events (session_id, type, payload) VALUES (sid, 'session_started', '[]'::jsonb);
    RAISE EXCEPTION 'Expected check_violation for non-object payload';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- 8. Payload over 1 KB
  BEGIN
    INSERT INTO events (session_id, type, payload)
    VALUES (sid, 'session_started', jsonb_build_object('pad', repeat('x', 1025)));
    RAISE EXCEPTION 'Expected check_violation for payload over 1 KB';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;
END $$;

ROLLBACK;

