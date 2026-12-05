# Historical evidence warehouse calibration

Issue #30, 2026-11-30. Public Apache-2.0 Dreaming Worker, no paid inference.
Read-only PostHog warehouse selection in the active project, table
`dreamingworkergithub_teashaman-cyber_theseus-dreaming-worker__pull_request_comments`.
Four selected public Codex comments independently matched GitHub by id,
PR, original_commit_id, path, original_line and created_at. The archived
finding text comes from public GitHub, not private telemetry. These are
selected calibration anchors, not a random or held-out corpus. All findings,
future fixes and witnesses are GOLD, never blind reviewer input.

## Observations

PR138 head 0958a0429c54415173c59344ba7c8eb26d0eff52: 18 exact-head checks
passed, six before and twelve at/after the review timestamp. Three Codex
findings on that exact head. Replayed the complete original budget verifier
on a temporary copy of public archived receipts: original cards=102; replacing
one count 2 by 2.5 gives 102.5 and is accepted. Final PR head
47f13b44d6e50dddc81d092ad1802894b4ee3f08 accepts the untouched control and
rejects the changed receipt. This is one independently reproduced defect,
not proof of the other findings or that the final file is defect-free.

Actual file-level AST import graph on 20 public OpenRCA Python modules:
42 edges, recursive UNION retrieves 17 files from verify_budget.py; matches
independent Python traversal. Reverse test-import edges are candidate
relations, not coverage. Closure is broad; symbol-level slicing needed.
No automatic dynamic-call or semantic completeness claim.

Exact-head quality artifact 15335135140 (run 46322582569), report's internal
sourceCommit checked. It covers 40 TypeScript files, not the Python review
target; target CRAP and line coverage UNKNOWN. Receipt retains artifact
hashes, not a made-up score or a global extrapolation.

PR123 head 03749e09916d1e2526341e55f57a203194bb228b: 17 exact-head checks
passed (8 before, 9 at/after review). Three selected mutation receipts from
run 46085184308, artifact IDs 15238804943, 15238709548, 15238843633.
Artifact suffix is CI merge commit ead39329bb1be08b6a307d9299c26ca576354d07;
GitHub parent and tree readback show same tree
80194790cb415446b8502f22f2743000f1812a84 as original reviewed head.
All three report 100% score, but scopes are source-batch-run.ts:1-102,
proposal-ledger-postgres.ts, source-batch-run.ts:103-203, none covers
source-batch-postgres.ts:440. Other shards not adjudicated here. This
Codex finding is a candidate, not independently reproduced in this pilot.
Original contract at specs/ledger/postgres-storage/verify.md:170-173 and
later regression test qa/postgres/source-empty-ack.mjs are public gold sources.

## Reproduction

Use a trusted local checkout of the public Dreaming Worker repository.
Create a disposable data directory. For each of the two PR138 revisions
above extract `git archive REV research/openrca research/runs/20261129-openrca-budget research/runs/20261129-openrca-telecom research/runs/20261129-openrca-trace`
into its own REV directory. Download the named quality artifact into qa/ and
three mutation receipt artifacts into mutation/, mutation-ledger-postgres/,
mutation-source-batch-pooled/ respectively (names/IDs in receipt and above;
quality name quality-report-0958a0429c54415173c59344ba7c8eb26d0eff52).
From the data directory run the absolute replay.py with the reviewer's
research/deepseek-harness on PYTHONPATH, Python 3.12 and DuckDB CLI 1.5.5.
This executes trusted public historical code, no model tools or credentials.
Do not send receipt.json or gold-anchors.json to a blind reviewer.

`duckdb -batch -bail -json :memory: < correlate.sql` reproduces the temporal
join on the archived metadata. `sha256sum -c SHA256SUMS` verifies the archive.
No new production corpus ingestion, permission or graph extension. Next:
freeze blind input manifest and test symbol-level retrieval on a historical
multi-file change, with separate independent gold and exact-scope QA.
