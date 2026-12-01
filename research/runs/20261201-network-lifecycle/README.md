# Network lifecycle: state-directed fault injection (#30)

Base b223ef7f232035d6607fbbf3a3aff53cefa36de7. Research only.
Original ComparisonHandler.do_POST is exercised using a local HTTP provider,
a synthetic admitted request and an in-memory downstream writer. No native
DSH process or external provider calls in this slice. Tracking references
are intentionally retained to check explicit cleanup rather than GC.

## Sources and transfer

- Legolas (NSDI 2024): https://www.usenix.org/conference/nsdi24/presentation/wu-haoze
  Abstract state-directed fault injection; our graph is manually extracted,
  not a reproduction of their automatic extraction algorithm.
- Sieve (ATC 2025): https://www.usenix.org/conference/atc25/presentation/dong
  Fail-slow I/O fault points; relevance by analogy, not a replication.
- Anduril (SOSP 2024): https://doi.org/10.1145/3694715.3695979
  Causal analysis and feedback-directed fault reproduction.
- RFC 9110 section 9.2.2: https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2
  Non-idempotent requests must not be blindly retried by a proxy.
- Repo Search live Turso + Kusto receipts in this directory: CLRS Lean
  BFS, bfsAux and bfsAux' at source 9352a92ba9b1d44ad1349f9e57ac31c858ec81b8,
  catalog 46520e15ed5e97636f3730c2ac2e95402b100676b6a026fdba4452bf4e29ff9d.
  Use visited-set and FIFO frontier to find shortest unit-edge witnesses.
  No claim of transferring a Lean proof to this Python implementation.
- PyBot audit: https://github.com/TeaShaman-cyber/theseus-research/issues/124
  Verified knowledge as explicit rules; no copied code, no model dependence.
  Avoid its observed mutable-state aliasing and swallowed failures.

## Observations

Original cleanup relies on connection.close, which cannot close a detached
response returned by getresponse when Connection: close is present.
A recorder exception during finally can also bypass connection.close.
With retained response references, the peer observes STILL_OPEN. This
proves an explicit ownership gap, not an unbounded production fd leak.
Two RED controls fail before ExitStack, then pass.

Python BFS and DuckDB recursive reachability agree on distances for the
same manually extracted graph: original 20 states, 23 edges, three
violating terminal classes; owned 17 states, 23 edges, zero violations.
Eight combinations per policy of attachment, drain and recorder fault:
original four failing resource postconditions, owned zero. All sixteen
cases use actual loopback sockets. The experimental wrapper registers
connection and response separately and uses ExitStack to close both
even after recorder failure; exceptions are not converted to success.

Two synthetic provider histories (effect applied or not applied) both
produce RemoteDisconnected after a single POST. No retry performed.
This is observational ambiguity, not evidence of actual provider billing.
Candidate policy: ambiguous dispatch must not grant retry authority.

Reproduce: python3 -B -m unittest -v test_lifecycle test_retry
and python3 -B lifecycle_model.py. The model assumes close succeeds and
does not cover concurrent requests, process crashes, deadlines in cleanup,
or retry admission implementation. No production modification or merge.
