# Independent process terminal custody (#30)

Following the interrupted corrected I slot in 20261204-shape-ranking-pairs,
this is an offline lifecycle experiment. The interruption cause is UNKNOWN;
no attempt to reproduce the ambiguous provider call or infer its billing.
Reuse the native user systemd manager (255.4 on exe.dev), not a persistent
custom scheduler. Transient services have RuntimeMaxSec=5s and
TimeoutStopSec=2s in this synthetic experiment. The observer is separate
from the service. ExecStopPost writes an exclusive, fsynced process terminal
receipt with only SERVICE_RESULT, EXIT_CODE and EXIT_STATUS. The atomic
publication pattern follows the existing response journal; the receipt
means process termination, not provider completion or correctness.

Five real local service cases passed: observer SIGKILL while worker active,
exit zero without response, nonzero exit, timeout before response, timeout
after response. The observer-disconnection case retains the synthetic
response and terminal status. The latter timeout retains response evidence
for independent validation. No remaining matching transient units observed.
Six focused unit tests, Ruff E9/F, six existing response journal tests and
seven existing dispatch identity tests passed. No provider requests.

Reproduce in an ordinary systemd user session from this directory:
    python3 -B -m unittest -v test_terminal
    python3 -B smoke.py

The smoke uses private temporary directories and fixed synthetic jobs only;
recorded results are aggregate synthetic evidence. This verifies survival
of local observer process death, not every SSH, provider, VM, filesystem
or power failure. Actual inference runner integration remains unverified.
A missing process receipt is UNKNOWN; response file presence alone never
establishes COMPLETE. Validate actual plan, wire, final digest, terminal
stream state and schema separately. Reuse existing exclusive dispatch
admission and do not replay uncertain attempts. No production modification,
new service dependency, standing service, permission or budget change.
