SELECT id, url, predicted_label, ROUND(probability::numeric, 3) AS olasilik, source, feedback, created_at
FROM predictions
WHERE source = 'live'
ORDER BY id DESC
LIMIT 10;

SELECT source, COUNT(*) FROM predictions GROUP BY source;

SELECT status, COUNT(*) FROM urls GROUP BY status;

SELECT id, model_name, ROUND(f1_score::numeric, 4) AS f1, is_active
FROM model_runs
ORDER BY f1_score DESC;

