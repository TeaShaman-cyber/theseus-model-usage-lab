# MiMo 2.6 Pro terminal observation — DSH / PR #259

Run: nanogpt-dsh-mimo-pr259-original-20261206
Model: xiaomi/mimo-v2.6-pro; reasoning effort high; serial provider
tool calls (parallel_tool_calls=false); output cap 65536.
Harness base: 63e639814872174f21fbaf72df95c778924bf81b.
Original assignment and 301 source blobs matched the frozen PR #259 plan.

## Native terminal receipt

- Native exit 0; strict run status INCOMPLETE (JSONDecodeError).
- 753.126 s; 20 logical/physical requests; 19/19 tool calls correlated;
  0 transport retries; 0 transport errors.
- 654,139 known input tokens; no unknown usage/cost fields.
- Subscription quota decreased by 654,139; remaining 44,985,205.
- 10 files read; 1,334/1,356 target lines (98.4%); 22 unread lines
  are all in tests/test_exact_text_grouping_conformance.py.
- All 301 source blob hashes, request transformations, response hashes
  and terminal receipts independently verified. Source unchanged.
- Cross-turn reasoning history retained in all 19 inspected follow-up
  requests; live stream emitted the reasoning delta field.
- Telemetry export: Grafana 200, Langfuse 200.

Receipt SHA256:
a54e400b260324c8be72dece8b86e9a337b35cced213edbb69196b53ea7ab445
Final response SHA256:
302aa71f0f42079f06e440d96440874074e119c5ef64d7b6bb250b5a4782d994

## Output-format and offline assessment

The model prefixed explanatory prose and wrapped its JSON in a Markdown
fence; the strict parser therefore rejected the response. One finding
also quoted only a substring of its source line. The original receipt and
final response remain unchanged. After extracting the fenced JSON and
normalizing that one quote to the exact source line in memory only,
the deterministic finding/coverage assessor accepted the four findings
and five unresolved items, with PARTIAL coverage. This is a recovered
assessment, not a retroactive strict PASS.

## Independent adjudication

1. mergeExactTextGroups([]) and no-argument call both throw
   GROUP_RESULT_LIMIT_INVALID because the default limit is zero.
   Reproduced; edge-case contract expectation remains a low-severity
   candidate because the helper is still unwired.
2. Missing deterministic-tie/repeat-stability test is supported by
   Slice 2 and the QA matrix; no such assertion exists in grouping tests.
3. README still documents _recall_candidate_rows(..., limit=10) while
   this diff renames the parameter to result_limit; confirmed the
   keyword no longer binds. Documentation regression.
4. occurrences:[null] becomes [{}]; occurrences:['ab'] becomes
   [{'0':'a','1':'b'}]. Confirmed malformed provenance is not rejected.

Targeted independent QA:
- 18 Python tests (test_corpus_search, test_exact_text_grouping_conformance) PASS.
  This resolves the model's FTS5/candidate-budget ordering uncertainty.
- 8 JS grouping tests PASS.
- The canonical full tools/dev/check was not run on the model's
  read-only source snapshot (it has no Git worktree metadata).

Four unresolved items remain: Top-K occurrence conservation semantics;
SQL-vs-JS provenance/rank field shape; fixture-vs-production row shape;
and SQL implementation conformance to the shared fixture. No code changed.
