-- Privacy audit: assert event payloads only contain allowed keys
-- and no text columns hold free text (drawings, names, etc.)
BEGIN;

DO $$
DECLARE
  bad_key text;
  bad_text text;
  bad_count int;
BEGIN
  -- Allowed payload keys per Appendix A.5:
  --   session_started: topic
  --   card_viewed:     topic, card_id
  --   own_idea_submitted: topic
  --   guess_chip_tapped: chip_id
  --   clue_used: level
  --   session_completed: topic, clues_total
  --   fallback_card_shown: reason

  -- Check for disallowed keys in payloads
  SELECT COUNT(*) INTO bad_count
  FROM events e,
       LATERAL jsonb_object_keys(e.payload) AS k(key)
  WHERE NOT (
    (e.type = 'session_started'     AND k.key IN ('topic'))
    OR (e.type = 'card_viewed'      AND k.key IN ('topic', 'card_id'))
    OR (e.type = 'own_idea_submitted' AND k.key IN ('topic'))
    OR (e.type = 'guess_chip_tapped'  AND k.key IN ('chip_id'))
    OR (e.type = 'clue_used'         AND k.key IN ('level'))
    OR (e.type = 'session_completed'  AND k.key IN ('topic', 'clues_total'))
    OR (e.type = 'fallback_card_shown' AND k.key IN ('reason'))
  );

  IF bad_count > 0 THEN
    SELECT k.key INTO bad_key
    FROM events e,
         LATERAL jsonb_object_keys(e.payload) AS k(key)
    WHERE NOT (
      (e.type = 'session_started'     AND k.key IN ('topic'))
      OR (e.type = 'card_viewed'      AND k.key IN ('topic', 'card_id'))
      OR (e.type = 'own_idea_submitted' AND k.key IN ('topic'))
      OR (e.type = 'guess_chip_tapped'  AND k.key IN ('chip_id'))
      OR (e.type = 'clue_used'         AND k.key IN ('level'))
      OR (e.type = 'session_completed'  AND k.key IN ('topic', 'clues_total'))
      OR (e.type = 'fallback_card_shown' AND k.key IN ('reason'))
    )
    LIMIT 1;
    RAISE EXCEPTION 'Disallowed payload key found: %, total violations: %', bad_key, bad_count;
  END IF;

  -- Check no payload value looks like base64 image data or free text (> 50 chars)
  SELECT COUNT(*) INTO bad_count
  FROM events e,
       LATERAL jsonb_each_text(e.payload) AS kv(key, value)
  WHERE length(kv.value) > 50;

  IF bad_count > 0 THEN
    SELECT kv.value INTO bad_text
    FROM events e,
         LATERAL jsonb_each_text(e.payload) AS kv(key, value)
    WHERE length(kv.value) > 50
    LIMIT 1;
    RAISE EXCEPTION 'Payload value exceeds 50 chars (possible free text or base64): %', left(bad_text, 60);
  END IF;

  -- Check sessions table path column only has known path values
  SELECT COUNT(*) INTO bad_count
  FROM sessions
  WHERE path IS NOT NULL
    AND path NOT IN ('legs', 'no_nose', 'fur', 'wings', 'sea', 'paint', 'air', 'own');

  IF bad_count > 0 THEN
    SELECT path INTO bad_text FROM sessions
    WHERE path IS NOT NULL
      AND path NOT IN ('legs', 'no_nose', 'fur', 'wings', 'sea', 'paint', 'air', 'own')
    LIMIT 1;
    RAISE EXCEPTION 'Unknown path value in sessions: %', bad_text;
  END IF;
END $$;

ROLLBACK;

