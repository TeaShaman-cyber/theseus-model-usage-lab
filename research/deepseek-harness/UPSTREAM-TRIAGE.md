# Upstream boundary: DSH is a dependency, not our product

Scope: headless review on trusted fixed fixtures; see #30. Keep the published
@deepseek-ai/dsh 0.2.2-rc.5 pin and lockfile. No auto-upgrade, no broad upstream
audit, no extra runtime permissions. Master and source release pins are
recorded in README.md; they are not source-to-binary attestations.

## Fault isolation

| Evidence | First investigation boundary |
|---|---|
| Invalid request before provider transport | Our budget/profile/relay; inspect native wire controls |
| HTTP rejection, missing SSE terminator, timeout | Provider/proxy/transport; compare direct bounded request |
| Same valid scripted SSE works directly, fails via native headless | DSH integration or DSH; minimize profile and compare upstream tests |
| Terminal length and no final text on direct and native | Model/provider output budget; not proof of a DSH defect |
| Valid terminal text rejected by our parser | Our schema/validator; compare exact pinned fixture and independently adjudicate |
| Incorrect finding in valid completed response | Model/task/evidence quality; check independent witness |
| Contradictory or missing observations | UNKNOWN; do not attribute root cause |

Existing keyless regression tests: smoke.py (native lifecycle and denial),
historical_keyless.py (read-only exact paths), packet_keyless.py (tools off,
wire controls), bounded_keyless.py (relay + native and direct failure).
Python tests exercise fragmented tool calls, limits, missing DONE, timeouts,
schema and evidence handling. Provider experiments share the same bounded
SSE decoder. Synthetic output is not evidence of real model quality.

Upstream repository: https://github.com/deepseek-ai/deepseek-harness
The published latest visible prerelease on 2026-11-30 is
[v0.2.3-alpha.3](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.3-alpha.3)
(2026-11-28). Release notes report fixes in sandbox permission handling,
invalid tool parameters, CLI startup and usage tracking. These are upstream
reports, not independently reproduced defects in our pinned version.
The pinned upstream source already contains headless profile/retry,
credentials, shutdown and compaction fixtures under apps/cli/tests.
GitHub Issues are disabled; Discussions are enabled. Do not start a fork
or publish a report without a narrow reproduced impact on our reviewer.
Use a minimal synthetic reproducer and exact version if reporting is
warranted. Never publish credentials, private code, raw reasoning or logs.
Candidate upgrades run the same keyless contracts independently before
changing the pin; compare failures, not just release notes.

## Stop rule

Only investigate failures that block our current acceptance criteria or
affect the integrity of evidence. If a minimal reproduction is unavailable,
record the boundary and UNKNOWN in #30, return to our own work. Do not
become maintainers of the upstream project.
