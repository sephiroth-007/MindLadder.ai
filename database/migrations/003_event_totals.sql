CREATE OR REPLACE VIEW v_event_totals AS
SELECT s.topic,
       COUNT(DISTINCT s.id) AS sessions,
       COUNT(DISTINCT s.id) FILTER (WHERE s.completed_at IS NOT NULL) AS completed_sessions,
       COUNT(*) FILTER (WHERE e.type = 'own_idea_submitted')  AS own_ideas,
       COUNT(*) FILTER (WHERE e.type = 'guess_chip_tapped')   AS guesses_tapped,
       COUNT(*) FILTER (WHERE e.type = 'clue_used')           AS clues_used,
       COUNT(*) FILTER (WHERE e.type = 'fallback_card_shown') AS fallbacks
FROM sessions s
LEFT JOIN events e ON e.session_id = s.id
GROUP BY s.topic;

