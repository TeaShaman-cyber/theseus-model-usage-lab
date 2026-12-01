-- Independent closed-form deadline candidates, no event stepping.
WITH inputs AS (
    SELECT * FROM (VALUES (0),(3),(6),(12)) s(setup)
    CROSS JOIN (VALUES (1),(3),(4),(5)) h(header_gap)
    CROSS JOIN (VALUES (1),(2),(3)) n(header_count)
    CROSS JOIN (VALUES (1),(3),(4),(5)) b(body_gap)
    CROSS JOIN (VALUES (1),(2),(3),(5)) m(body_count)
    CROSS JOIN (VALUES ('done'),('eof'),('reset')) t(terminal)
), times AS (
    SELECT *, setup + header_gap * header_count AS headers,
       setup + header_gap * header_count + body_gap * body_count AS finish
    FROM inputs
), candidates AS (
    SELECT *, 'TOTAL_TIMEOUT' AS outcome, 12 AS "at", 0 AS priority FROM times WHERE finish >= 12
    UNION ALL SELECT *, 'HEADER_TIMEOUT', setup+6, 1 FROM times WHERE headers >= setup+6
    UNION ALL SELECT *, 'HEADER_IDLE', setup+4, 2 FROM times WHERE header_gap >= 4
    UNION ALL SELECT *, 'BODY_TIMEOUT', headers+8, 1 FROM times WHERE finish >= headers+8
    UNION ALL SELECT *, 'BODY_IDLE', headers+4, 2 FROM times WHERE body_gap >= 4
    UNION ALL SELECT *, CASE terminal WHEN 'done' THEN 'COMPLETE' WHEN 'eof' THEN 'INCOMPLETE' ELSE 'ERROR' END, finish, 3 FROM times
)
SELECT setup,header_gap,header_count,body_gap,body_count,terminal,outcome,"at"
FROM candidates
QUALIFY row_number() OVER (PARTITION BY setup,header_gap,header_count,body_gap,body_count,terminal ORDER BY "at",priority)=1
ORDER BY setup,header_gap,header_count,body_gap,body_count,terminal,outcome,"at";
