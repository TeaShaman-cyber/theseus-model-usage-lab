# Native file versus SQL evidence pilot

Issue #30. Public synthetic 25-line receipt.py fixture; independent executable
Boolean witness. Identical task, DSH rc.5, DeepInfra model ID, low reasoning
requested, 2048 output cap and at most four requests per arm. File arm uses
native read only; SQL arm uses catalog/search/read. Not a comparison against
the full native file search toolset or a blind general review.

At 69cc9bd9f1dd236651faefa65bd79844d55c9885 both actual native keyless arms
completed with correct scripted verdict, file 2 model requests/1 tool, SQL
3 requests/2 tools. Scripted choices and synthetic usage are NOT model quality
or cost evidence.

One live file request HTTP 200 returned tool_calls, 640 input/66 output,
reported reasoning 0, estimated USD 0.000082124. Relay rejected read_window
before executing the tool, so no completed review. The exact raw arguments
were not retained; whether path or window was responsible is UNKNOWN.
Tempo and Langfuse independently read back trace
5c021c5c0d9a8c14f4bfa6624c3d27a6, both completion/tool integrity false.
Stopped paid pilot after policy rejection, no retry and no live SQL call.

At 4e4a44254326f6ce7f742b461285433b206d1854 the policy permits bounded
partial reads within exactly the same relative fixture path, and distinguishes
argument_shape, path and read_window. RED/GREEN regression and 54 tests pass.
The native file mock was rerun with offset=13, limit=2 through an in-process
scripted-answer wrapper; evidence lines exactly [13,14], completed and
correlated. SQL mock rerun unchanged, 6 distinct evidence lines. Both
fixtures unchanged. No claim that this fixes the original unknown arguments.

Potential next factor: DuckPGQ community extension (SQL/PGQ property graph
queries, https://duckdb.org/community_extensions/extensions/duckpgq).
Explore for call/dependency/test/requirement relationships only when
multi-file evidence retrieval requires graph traversal. Do not mix it
with the current simple retrieval baseline. Neither duckpgq nor duckgql
appeared in reviewer VM's current duckdb_extensions() query; no extension
installed or activated. Version compatibility remains unverified.

SHA256SUMS covers the five local receipts. No new credentials, judges,
production permissions, or arbitrary SQL. Live comparison remains partial.
