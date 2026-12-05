# Original-head qualification replacement control (#30)

One fresh independent positive control replacing the unscorable r3
transport failure in the semantic sample only. The failed attempt remains
in the operational reliability denominator. Exact same original head,
assignment, source roster, canonical reasoning mapping, tools, low/65536
and deadlines. No previous answer, evaluator gold or automatic retry.
Do not start until repaired-r3 is terminal and subscription-only admission
is verified. If this also fails, retain both failures and reassess rather
than repeat indefinitely.

## Terminal result: operator-induced artifact loss

UNSCORED_OPERATOR_ERROR, not a model miss or transport failure.
Systemd invocation 65ece059b8f149d4a4f210865d74adf5,
20:09:39–20:13:11 UTC, exit 1. Last live observation at 20:13:00
UTC: nine terminal records. Earlier 20:11:38 UTC observation:
seven requests, six terminal records, 4,718 reported reasoning tokens.
Do not equate terminal-record count with successful streams.

The evaluator's temporary-directory command registered an EXIT trap
using a mutable shell variable, then reassigned that variable to the
active experiment's runtime directory during status inspection.
At shell exit the cleanup removed the active run's directory instead
of its disposable donor directory. Journal independently records
FileNotFoundError at runner line 203 (opening live directory) and
lifecycle.py line 43 (opening run base), followed by exit-code failure.
Both experiment and exit receipts are absent. Raw wire custody lost.
No recoverable canonical-history audit, final verdict, per-attempt
usage or exact cost claim. All 301 source blobs still verified in
retained workspace /var/tmp/dsh-retained-review-zyqum56e.

Account quota 54,418,191 before admission; later observation 54,075,572,
difference 342,619. This is an account-level delta, not verified
per-request usage. Subscription-only policy still verified. No active
reviewer service at postcondition check.

Corrective operational rule for evaluator commands: separate temporary
directory identity from experiment paths; bind cleanup to an immutable
temporary path and validate it before removal. Never combine cleanup
with a mutable variable shared by live status probes. No deletion or
replay of the remaining custody while adjudicating this incident.

Five scored target-specific passes across seven attempts, one transport
failure and one operator error. Keep both in the attempt register,
separate failure domains. Third original-head scorable observation
remains missing. Do not repeatedly rerun the same case now; proceed
with already frozen PR352 pair and revisit the missing positive
control after diverse cases. No change to native harness or production QA.
