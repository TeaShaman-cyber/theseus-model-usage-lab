-- Run from the directory containing wire.json, using a fresh disposable DB.
CREATE TABLE requests AS SELECT unnest(requests, recursive := true) FROM read_json_auto('wire.json');
CREATE TABLE blocks AS SELECT unnest(blocks, recursive := true) FROM read_json_auto('wire.json');
CREATE TABLE links AS SELECT unnest(links, recursive := true) FROM read_json_auto('wire.json');
CREATE TABLE fixture_lines AS SELECT unnest(fixture_lines, recursive := true) FROM read_json_auto('wire.json');
CREATE TABLE controls AS SELECT unnest(controls, recursive := true) FROM read_json_auto('wire.json');

-- Per-turn context and model-facing reference token counts.
SELECT version, scenario, turn, messages, reference_token_count, reference_flatten_equal,
       rendered_tool_result_markers
FROM requests ORDER BY version, scenario, turn;

-- Role and representation at the actual outgoing HTTP boundary.
SELECT version, scenario, role, shape, system_reminder, count(*) AS appearances, sum(chars) AS chars
FROM blocks GROUP BY ALL ORDER BY ALL;

-- Replay count, NOT a measure of KV cache hits or removable context.
SELECT version, scenario, sum(chars) AS transmitted_chars,
       sum(chars) FILTER (WHERE occurrence = 1) AS unique_role_text_chars
FROM (
    SELECT *, row_number() OVER (
        PARTITION BY version, scenario, role, sha256
        ORDER BY turn, message_index, block_index
    ) AS occurrence FROM blocks
) GROUP BY ALL ORDER BY ALL;

-- Match proposals and tool results in the same outgoing request.
WITH p AS (SELECT version, scenario, turn, call_id, tool FROM links WHERE kind = 'proposal'),
     r AS (SELECT version, scenario, turn, call_id FROM links WHERE kind = 'result')
SELECT p.version, p.turn, p.call_id, p.tool, count(r.call_id) AS matched_results
FROM p LEFT JOIN r USING (version, scenario, turn, call_id)
GROUP BY ALL ORDER BY ALL;

-- Deterministic evidence selection for an already-known target, not blind defect discovery.
SELECT source_sha256, list(struct_pack(line_no := line_no, text := text) ORDER BY line_no) AS evidence,
       sha256(string_agg(text, chr(10) ORDER BY line_no)) AS excerpt_sha256
FROM fixture_lines WHERE line_no BETWEEN 54 AND 60 GROUP BY source_sha256;
