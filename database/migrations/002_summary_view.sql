CREATE OR REPLACE VIEW v_session_summary AS
SELECT s.id AS session_id,
       s.topic,
       LEAST(s.step - 1, 6) AS steps_done,
       (s.completed_at IS NOT NULL) AS completed,
       COUNT(*) FILTER (WHERE e.type = 'own_idea_submitted')  AS own_ideas,
       COUNT(*) FILTER (WHERE e.type = 'guess_chip_tapped')   AS guesses_tapped,
       COUNT(*) FILTER (WHERE e.type = 'clue_used')           AS clues_used,
       COUNT(*) FILTER (WHERE e.type = 'fallback_card_shown') AS fallbacks
FROM sessions s
LEFT JOIN events e ON e.session_id = s.id
GROUP BY s.id;

