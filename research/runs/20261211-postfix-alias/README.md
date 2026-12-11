# Post-fix synthetic history compatibility regression (#49)

Provider confirmation 2026-12-11, #49 comment 7614834466. Reuse
the exact authored artificial history from the Dec 5 encoding audit.
Only reduce output allowance from 65536 to 2048 for a short label
answer. Original request hashes and one-field difference verified.
Two balanced pairs, four maximum attempts, same synthetic note, no
actual tool calls, no real private reasoning. No retry or paid
fallback. Automatic subscription route, requested low effort.
Compare exact answer category and reported input counts against
the historical 414/1024 split; independently read back billing.
Repeated same fixture, unknown upstream identity; cannot establish
all-backend coverage or actual backend prompt rendering. No claim
about hidden chain of thought. Production relay normalization retained.

## Observed result, 2026-12-11

All four completed HTTP200/DONE/stop, exact synthetic label, no tool
calls, prompt tokens 1024 each. Previously legacy 414/UNKNOWN versus
canonical 1024/exact. This fixture now passes in both aliases, two
observations each. Four same-key billing records match SSE usage,
recorded monetary cost zero, observed quota debit 4096. Legacy cached
tokens 0/0; canonical 768/768. Cache asymmetry is observed but not
attributable to alias or backend without further controls. No latency
or output-depth equivalence claim. Original history reused, output cap
reduced; automatic route and effective upstream unknown. No direct
observation of backend rendering or all-backend coverage. No new
real reasoning data retained. Raw SSE not retained, digests observed.
No interrupted-stream test or legacy endpoint test. Keep canonical
relay normalization; no production change.
