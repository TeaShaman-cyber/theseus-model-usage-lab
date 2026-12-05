# Native repository scope feedback (#30)

Owner requested returning an ordinary explanatory denial to the model rather
than terminating a review for unavailable repository evidence. Both historical
PR352 baseline attempts remain INCOMPLETE and unscored.

Implementation d8651c1 uses the native DSH ToolGuard and the existing relay.
For scope-denied well-formed read/grep/glob proposals the relay projects only
the arguments to a reserved absent path; the original excluded operation
never reaches the native executor. All delivered proposals are checked by the
existing strict scope validator. The original wire and projected delivery
have separate digests; the original tool identity and arguments are restored
in provider-facing history only after a correlated native denial. Unknown
tools, malformed protocol and unverified feedback still fail closed.

Observed deterministic controls, pinned DSH 0.2.2-rc.5, Node 24.20.0:
- Native guard unit suite: 3/3.
- Python harness suite at d8651c1: 171/171.
- Native guard fixture at aa98ea2: four requests, seven correlated tool
  calls/results, three denials, successful mixed-batch peer and subsequent
  allowed searches, native exit 0. Excluded fixture content absent.
- Strict-relay projected fixture at d8651c1: same counts, three independently
  reconstructed projections and original histories, final receipt, native
  exit 0, unchanged sources, excluded fixture content absent.
- Missing-guard negative control at 27c2742: native exit 1, two upstream
  requests, three projected denials, no excluded content delivered; no
  unverified denial reaches a subsequent provider request.
- External inference calls: zero.

The candidate currently admits scope feedback only against a local synthetic
provider. Default live policy has not changed. CI smoke now includes both
strict-relay positive and missing-guard negative native controls.
Next: qualify an explicit research-only live profile against the same
historical PR352 assignment after exact-head CI. Do not pool results with
the original strict-termination cohort. No new access, production promotion
or paid route.
