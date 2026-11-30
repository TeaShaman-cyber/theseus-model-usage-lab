SELECT "case", source_sha256, string_agg(text, chr(10) ORDER BY line_no) AS excerpt
        FROM read_json_auto('fixture.ndjson') WHERE line_no BETWEEN 54 AND 60
        GROUP BY "case", source_sha256 ORDER BY "case"
