-- Read-only helper: recent sessions for development and demo inspection
SELECT id,
       topic,
       step,
       path,
       clue_level,
       ai_calls,
       created_at,
       completed_at
FROM sessions
ORDER BY created_at DESC
LIMIT 20;

