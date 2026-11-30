-- Gold anchors are offline labels, never part of blind reviewer input.
-- Exact revision only; a passed check is not an assertion of line coverage.
WITH anchors AS (SELECT * FROM read_json_auto('gold-anchors.json')),
checks AS (SELECT * FROM read_json_auto('checks.json'))
SELECT a.pr,a.id,a.revision,a.path,a.line,
       count(c.name) AS exact_revision_checks,
       count(c.name) FILTER (WHERE c.conclusion='success' AND c.completed_at < a.created_at) AS passed_before_review,
       count(c.name) FILTER (WHERE c.conclusion='success' AND c.completed_at >= a.created_at) AS passed_at_or_after_review
FROM anchors a LEFT JOIN checks c USING(revision)
GROUP BY ALL ORDER BY a.pr,a.id;
