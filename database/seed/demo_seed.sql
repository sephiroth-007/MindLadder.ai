-- 12 clearly fake demo sessions across both topics (no names or free text)
-- Refreshed in Phase 6 for a believable own-ideas vs guesses split in v_event_totals
INSERT INTO sessions (id, topic, step, path, clue_level, ai_calls, created_at, completed_at) VALUES
  ('00000000-0000-4000-8000-000000000001', 'moon-animal', 7, 'no_nose', 0, 1, now() - interval '6 hours', now() - interval '5 hours 52 minutes'),
  ('00000000-0000-4000-8000-000000000002', 'moon-animal', 7, 'legs',    0, 1, now() - interval '5 hours', now() - interval '4 hours 50 minutes'),
  ('00000000-0000-4000-8000-000000000003', 'moon-animal', 7, 'fur',     0, 0, now() - interval '4 hours', now() - interval '3 hours 51 minutes'),
  ('00000000-0000-4000-8000-000000000004', 'moon-animal', 4, 'wings',   2, 1, now() - interval '3 hours', NULL),
  ('00000000-0000-4000-8000-000000000005', 'moon-animal', 2, NULL,      1, 1, now() - interval '2 hours', NULL),
  ('00000000-0000-4000-8000-000000000006', 'moon-animal', 7, 'no_nose', 0, 1, now() - interval '1 hour',  now() - interval '53 minutes'),
  ('00000000-0000-4000-8000-000000000007', 'sky-blue',    7, 'air',     0, 0, now() - interval '5 hours', now() - interval '4 hours 54 minutes'),
  ('00000000-0000-4000-8000-000000000008', 'sky-blue',    7, 'sea',     0, 0, now() - interval '4 hours', now() - interval '3 hours 55 minutes'),
  ('00000000-0000-4000-8000-000000000009', 'sky-blue',    7, 'own',     0, 1, now() - interval '3 hours', now() - interval '2 hours 52 minutes'),
  ('00000000-0000-4000-8000-000000000010', 'sky-blue',    5, 'paint',   1, 0, now() - interval '2 hours', NULL),
  ('00000000-0000-4000-8000-000000000011', 'sky-blue',    7, 'air',     0, 0, now() - interval '1 hour',  now() - interval '55 minutes'),
  ('00000000-0000-4000-8000-000000000012', 'sky-blue',    3, 'sea',     3, 0, now() - interval '30 minutes', NULL)
ON CONFLICT (id) DO NOTHING;

-- Events for demo sessions (idempotent on re-run)
-- Believable mix: moon has more own_ideas (draw step), sky has more guesses (guess step)
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM events WHERE session_id = '00000000-0000-4000-8000-000000000001'
  ) THEN
    INSERT INTO events (session_id, type, card_no, payload) VALUES
      -- Session 1 (moon completed: own idea step 1 + clue)
      ('00000000-0000-4000-8000-000000000001', 'session_started',    NULL, '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000001', 'card_viewed',        1,    '{"topic":"moon-animal","card_id":"moon-animal:1"}'::jsonb),
      ('00000000-0000-4000-8000-000000000001', 'own_idea_submitted', 1,    '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000001', 'clue_used',          3,    '{"level":1}'::jsonb),
      ('00000000-0000-4000-8000-000000000001', 'session_completed',  6,    '{"topic":"moon-animal","clues_total":1}'::jsonb),

      -- Session 2 (moon completed: own idea)
      ('00000000-0000-4000-8000-000000000002', 'session_started',    NULL, '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000002', 'card_viewed',        1,    '{"topic":"moon-animal","card_id":"moon-animal:1"}'::jsonb),
      ('00000000-0000-4000-8000-000000000002', 'own_idea_submitted', 1,    '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000002', 'session_completed',  6,    '{"topic":"moon-animal","clues_total":0}'::jsonb),

      -- Session 3 (moon completed: own idea + fallback)
      ('00000000-0000-4000-8000-000000000003', 'session_started',     NULL, '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000003', 'own_idea_submitted',  1,    '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000003', 'fallback_card_shown', 4,    '{"reason":"image"}'::jsonb),
      ('00000000-0000-4000-8000-000000000003', 'session_completed',   6,    '{"topic":"moon-animal","clues_total":0}'::jsonb),

      -- Session 4 (moon in progress: own idea + 2 clues)
      ('00000000-0000-4000-8000-000000000004', 'session_started',    NULL, '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000004', 'own_idea_submitted', 1,    '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000004', 'clue_used',          4,    '{"level":1}'::jsonb),
      ('00000000-0000-4000-8000-000000000004', 'clue_used',          4,    '{"level":2}'::jsonb),

      -- Session 5 (moon in progress: own idea + 1 clue)
      ('00000000-0000-4000-8000-000000000005', 'session_started',    NULL, '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000005', 'own_idea_submitted', 1,    '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000005', 'clue_used',          2,    '{"level":1}'::jsonb),

      -- Session 6 (moon completed: own idea)
      ('00000000-0000-4000-8000-000000000006', 'session_started',    NULL, '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000006', 'own_idea_submitted', 1,    '{"topic":"moon-animal"}'::jsonb),
      ('00000000-0000-4000-8000-000000000006', 'session_completed',  6,    '{"topic":"moon-animal","clues_total":0}'::jsonb),

      -- Session 7 (sky completed: guess chip air)
      ('00000000-0000-4000-8000-000000000007', 'session_started',   NULL, '{"topic":"sky-blue"}'::jsonb),
      ('00000000-0000-4000-8000-000000000007', 'card_viewed',       1,    '{"topic":"sky-blue","card_id":"sky-blue:1"}'::jsonb),
      ('00000000-0000-4000-8000-000000000007', 'guess_chip_tapped', 1,    '{"chip_id":"air"}'::jsonb),
      ('00000000-0000-4000-8000-000000000007', 'session_completed', 6,    '{"topic":"sky-blue","clues_total":0}'::jsonb),

      -- Session 8 (sky completed: guess chip sea)
      ('00000000-0000-4000-8000-000000000008', 'session_started',   NULL, '{"topic":"sky-blue"}'::jsonb),
      ('00000000-0000-4000-8000-000000000008', 'guess_chip_tapped', 1,    '{"chip_id":"sea"}'::jsonb),
      ('00000000-0000-4000-8000-000000000008', 'session_completed', 6,    '{"topic":"sky-blue","clues_total":0}'::jsonb),

      -- Session 9 (sky completed: own idea + clue)
      ('00000000-0000-4000-8000-000000000009', 'session_started',    NULL, '{"topic":"sky-blue"}'::jsonb),
      ('00000000-0000-4000-8000-000000000009', 'own_idea_submitted', 1,    '{"topic":"sky-blue"}'::jsonb),
      ('00000000-0000-4000-8000-000000000009', 'clue_used',          1,    '{"level":1}'::jsonb),
      ('00000000-0000-4000-8000-000000000009', 'session_completed',  6,    '{"topic":"sky-blue","clues_total":1}'::jsonb),

      -- Session 10 (sky in progress: guess chip paint + fallback)
      ('00000000-0000-4000-8000-000000000010', 'session_started',     NULL, '{"topic":"sky-blue"}'::jsonb),
      ('00000000-0000-4000-8000-000000000010', 'guess_chip_tapped',   1,    '{"chip_id":"paint"}'::jsonb),
      ('00000000-0000-4000-8000-000000000010', 'fallback_card_shown', 3,    '{"reason":"timeout"}'::jsonb),

      -- Session 11 (sky completed: guess chip air)
      ('00000000-0000-4000-8000-000000000011', 'session_started',   NULL, '{"topic":"sky-blue"}'::jsonb),
      ('00000000-0000-4000-8000-000000000011', 'guess_chip_tapped', 1,    '{"chip_id":"air"}'::jsonb),
      ('00000000-0000-4000-8000-000000000011', 'session_completed', 6,    '{"topic":"sky-blue","clues_total":0}'::jsonb),

      -- Session 12 (sky in progress: guess chip sea + 3 clues)
      ('00000000-0000-4000-8000-000000000012', 'session_started',   NULL, '{"topic":"sky-blue"}'::jsonb),
      ('00000000-0000-4000-8000-000000000012', 'guess_chip_tapped', 1,    '{"chip_id":"sea"}'::jsonb),
      ('00000000-0000-4000-8000-000000000012', 'clue_used',         3,    '{"level":1}'::jsonb),
      ('00000000-0000-4000-8000-000000000012', 'clue_used',         3,    '{"level":2}'::jsonb),
      ('00000000-0000-4000-8000-000000000012', 'clue_used',         3,    '{"level":3}'::jsonb);
  END IF;
END $$;
