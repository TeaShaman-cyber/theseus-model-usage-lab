# Reasoning mode contrast — 2026-12-01

Issue #30, execution source head 4c4d5a43fdf52f4af7779db2dd397911ca1c8511.
Two owner-authorized single native DSH rc.5 sessions, public calibration
packet and protocol hashes identical to the 2048/8192 experiments. No
MCP, tools, retries, or other models. DeepInfra documented none disables
thinking; omitting max_tokens uses the smaller of 65536 and remaining
context. In default arm local runtime/admission cap 65536, provider
max_tokens absent, low reasoning retained. Finite 600s stream deadline,
650s subprocess timeout and 32 MiB stream bound; not literally unlimited.
Provider docs: https://deepinfra.com/blog/deepseek-v4-1-flash-model-overview-integration

Off: input 6410, output 239, reasoning 0, 5.302s, estimate $0.000698446.
HTTP200 and native completed, reviewer rejected anchor (line 35 vs 36).
Claim assumes changed ranking, inconsistent with original whole-card prefix
contract. Producer trace_batch.py:101-113 and budget.py:8-17 use one
card ordering; 1800 deterministic threshold checks pass. Packet omitted
prefix and producer, a concrete context weakness; do not attribute error
solely to model. No original gold defect found.

Default: input 6433, output 35897, reasoning 35531, other output 366,
255.507s, estimate $0.01058793568, cached input 6272. HTTP200, stop,
complete stream and native terminal, acceptance passed two exact anchors.
Both findings independently reproduced on original full public verifier:
51-query unchanged control succeeds; false->0 and 890->442 bytes accepted
at day 2020_04_11 row0 retrospective M/1024, one-card floor 443.
Later fixed revision accepts untouched control and rejects both changes.
Original known fractional-card defect not detected; calibration case,
not holdout, no population-level accuracy claim. The two findings differ
from four visible Codex comments on verify_budget.py in PR138, but not a
claim of novelty across all history. Actual debit not reconciled.

Grafana readback: off model stop/0 reasoning root error; default both
spans OK, model stop/35531 reasoning. Langfuse usage and deterministic
completion scores independently verified. Historical Hermes aggregate
metadata only (no raw private trace content or IDs): historical-usage.json.
Counted API generation observations by exact name and model, did not
combine alias counters. Tempo paired examples selected for high reasoning,
not a representative sample. Mimir name query returned no matches.

run.py.txt preserves exact executed paid experiment source as inert
archive evidence, not an automatic entrypoint. witness.py.txt preserves
minimal independent replay. SHA256SUMS covers receipts and source.
Prior two archived runnable scripts have Sonar S8707 findings on their
arbitrary receipt paths; latest draft gate FAIL before this archive.
No production code changes or suppression of those findings in this task.
