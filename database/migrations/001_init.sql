CREATE TABLE IF NOT EXISTS sessions (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  topic        text NOT NULL CHECK (topic IN ('moon-animal', 'sky-blue')),
  step         int  NOT NULL DEFAULT 1 CHECK (step BETWEEN 1 AND 7),
  path         text NULL,
  clue_level   int  NOT NULL DEFAULT 0 CHECK (clue_level BETWEEN 0 AND 3),
  ai_calls     int  NOT NULL DEFAULT 0 CHECK (ai_calls BETWEEN 0 AND 6),
  created_at   timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz NULL
);

CREATE TABLE IF NOT EXISTS events (
  id         bigserial PRIMARY KEY,
  session_id uuid NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  type       text NOT NULL CHECK (type IN (
               'session_started', 'card_viewed', 'own_idea_submitted',
               'guess_chip_tapped', 'clue_used', 'session_completed',
               'fallback_card_shown')),
  card_no    int  NULL CHECK (card_no BETWEEN 1 AND 7),
  payload    jsonb NOT NULL DEFAULT '{}'::jsonb
               CHECK (jsonb_typeof(payload) = 'object' AND length(payload::text) <= 1024),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS events_session_idx ON events (session_id, created_at);
CREATE INDEX IF NOT EXISTS events_type_idx    ON events (type);
CREATE UNIQUE INDEX IF NOT EXISTS events_card_viewed_once
  ON events (session_id, card_no) WHERE type = 'card_viewed';
CREATE UNIQUE INDEX IF NOT EXISTS events_fallback_once
  ON events (session_id, card_no) WHERE type = 'fallback_card_shown';

