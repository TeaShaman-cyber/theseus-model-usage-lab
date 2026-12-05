-- Finite schedule projection; each gap ends in a complete SSE line or EOF.
-- No claim of byte-level TCP/HTTP refinement, probability, or full program coverage.
WITH inputs AS (
 SELECT p.policy,h.header_s,g.gap_s,n.steps,e.terminal
 FROM (VALUES ('current'),('candidate')) p(policy)
 CROSS JOIN (VALUES (1),(44),(46),(299),(301)) h(header_s)
 CROSS JOIN (VALUES (1),(44),(46),(200),(299),(301)) g(gap_s)
 CROSS JOIN (VALUES (1),(2),(4),(20)) n(steps)
 CROSS JOIN (VALUES ('done'),('eof'),('malformed'),('reset')) e(terminal)
), bounds AS (
 SELECT *, CASE WHEN policy='current' THEN 45 ELSE 300 END AS idle_s FROM inputs
)
SELECT policy,header_s,gap_s,steps,terminal,
 CASE WHEN header_s>idle_s THEN 'HEADER_TIMEOUT'
 WHEN gap_s>idle_s THEN 'IDLE_TIMEOUT'
 WHEN (steps-CASE WHEN policy='current' AND terminal IN ('eof','reset') THEN 1 ELSE 0 END)*gap_s>600 THEN 'TOTAL_TIMEOUT'
 WHEN terminal='done' THEN 'COMPLETE'
 WHEN terminal='eof' THEN 'INCOMPLETE'
 ELSE 'ERROR' END AS outcome
FROM bounds ORDER BY ALL;
