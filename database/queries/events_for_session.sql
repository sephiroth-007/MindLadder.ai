-- Read-only helper: events for the most recent session (or replace with a specific UUID)
SELECT e.id,
       e.session_id,
       e.type,
       e.card_no,
       e.payload,
       e.created_at
FROM events e
WHERE e.session_id = (
  SELECT id FROM sessions ORDER BY created_at DESC LIMIT 1
)
ORDER BY e.created_at ASC, e.id ASC;

