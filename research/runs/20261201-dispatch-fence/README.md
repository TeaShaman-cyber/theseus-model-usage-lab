# Durable one-shot dispatch fence (#30)

Base f092f2da3c18fbc05e9d4075a5b21080ee78481f.
Research only: no live transport wiring, spending or retry policy changes.

## Mechanism

A trusted supervisor assigns a stable logical turn ID (not a payload hash).
A private, already-durable local directory is shared by all cooperating
workers. Atomically create the ID marker with O_EXCL and O_NOFOLLOW,
write the request digest, flush and fsync the file, then fsync the directory.
Only the successful creator may invoke its one-shot dispatch callback.
Never delete or rearm a marker, even if it is empty, corrupt or the sync
operation fails. The marker is a consumed admission, NOT proof of delivery,
provider execution, billing, or review completion.

The digest is metadata supplied by the trusted caller: this prototype
does not independently bind it to the actual HTTP request. The callback
is assumed to perform at most one dispatch. Reusing an ID with a different
digest is blocked; distinct logical turns may have identical payloads.
A supervisor must persist ID assignment and bind provider/model/payload
before integrating this mechanism. Do not generate a fresh ID on retry.

## Evidence

RED: volatile-only baseline admitted all eight competing processes and
allowed replay after process exit. GREEN: 13 tests, including eight actual
processes racing on one directory and one loopback POST effect; abrupt
os._exit before POST (zero effects, replay blocked), and after POST (one
effect, replay blocked). Injected file/directory fsync failures prevent
the callback, and an existing empty/corrupt/symlink marker blocks without
following it. File fsync precedes directory fsync, both precede callback.
Callback exception does not rearm. No inference or external provider calls.

Python BFS and DuckDB recursive SQL agree on reachable state sets of the
same hand-specified finite model. Candidate 28 states / 54 edges, no
double-send violation; nonexclusive reservation, send before durable
sync, and marker deletion each give a counterexample (5, 6, 7 events).
Storage crash is an abstract transition, not a physical power-loss test.
Process death controls use real Linux processes and loopback HTTP.

## Boundaries

At-most-one callback per ID within a shared local durable directory and
cooperating trusted processes, assuming filesystem exclusive creation
and fsync guarantees. No exactly-once delivery: a crash before sending
can permanently consume the ID. No protection against rollback, loss of
the directory, other hosts, hostile same-UID mutation, filesystem failure
after acknowledged sync, multiple dispatches inside a callback, or ID
assignment mistakes. No garbage collection policy or global durable
attempt deadline implemented. A fresh logical turn requires separate
supervisor authority. No automatic replay based on provider status.

Reproduce with Python 3.12 and pinned DuckDB:
    python3 -B -m unittest -v test_fence
    python3 -B model.py | diff - model.json
    sha256sum -c SHA256SUMS

Next: source-bound stable identity from the actual supervisor turn and
request envelope; integrate admission with existing response custody
without conflating dispatch reservation with completion.

Maintenance: source base 51f5aaf7be88cb33dc0830547ebcebe0619717e9.
The worker now receives an inherited directory fd instead of opening a
command-line path; reservation filenames are SHA-256-derived safe basenames.
The experiment model and recorded results are unchanged. This is a new
prototype layout, not a migration of live reservations.
