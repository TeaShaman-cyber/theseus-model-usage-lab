# Corrected J control with independent process custody (#30)

Prospectively frozen in 6f7fc49. New single attempt on the previously
unadmitted corrected J wire. The interrupted corrected I slot and the old
stopped cohort remain unchanged. No retry or paid fallback.

Executed in transient user systemd unit mul-shape-terminal-6f7fc49.service,
Type=exec, Restart=no, RuntimeMaxSec=320s, TimeoutStopSec=5s, stdout discarded,
with the existing Python probe, PYTHONPATH pointing at deepseek-harness,
and ExecStopPost invoking the tested terminal.py. The start command returned
while the service was active; later independent readback found the service
inactive and both response and terminal records present. Exit 0, service
result success. No matching transient unit remains. This establishes live
integration for one attempt, not universal crash or SSH immunity.

Provider response HTTP 200, stop/DONE, complete text and matching digests.
3300 input, 15975 completion, 15727 reasoning, 19275 total tokens;
195.726 seconds. Account billing unknown. Strict schema FAIL: findings
contains a stray string qa_known and the finding lacks the boolean field.
Raw content did not repeat the historical wrong-population defect, but raised
an empty-gold concern outside the valid engineering roster: the corrected
filter and independent audit exclude control queries and the en/ru gold
sets are nonempty. No supported new finding within scope. The invalid
response is not a CLEAN verdict; no post-hoc repair or further dispatch.

Custody verification: frozen plan/admission/dispatch hashes, exact wire,
prompt, source and final content identities, terminal status, token total,
strict schema failure independently read back. Existing report_summary.py
replay PASS. No model-specific settings, product code or QA gate changed.
