BEGIN;

DO $$
DECLARE
  sid uuid;
BEGIN
  INSERT INTO sessions (topic) VALUES ('moon-animal') RETURNING id INTO sid;

  -- Valid upper bounds: clue_level = 3, ai_calls = 6
  UPDATE sessions SET clue_level = 3, ai_calls = 6 WHERE id = sid;

  -- clue_level = 4 must fail
  BEGIN
    UPDATE sessions SET clue_level = 4 WHERE id = sid;
    RAISE EXCEPTION 'Expected check_violation for clue_level = 4';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- clue_level = -1 must fail
  BEGIN
    UPDATE sessions SET clue_level = -1 WHERE id = sid;
    RAISE EXCEPTION 'Expected check_violation for clue_level = -1';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- ai_calls = 7 must fail
  BEGIN
    UPDATE sessions SET ai_calls = 7 WHERE id = sid;
    RAISE EXCEPTION 'Expected check_violation for ai_calls = 7';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;

  -- ai_calls = -1 must fail
  BEGIN
    UPDATE sessions SET ai_calls = -1 WHERE id = sid;
    RAISE EXCEPTION 'Expected check_violation for ai_calls = -1';
  EXCEPTION WHEN check_violation THEN
    NULL;
  END;
END $$;

ROLLBACK;

