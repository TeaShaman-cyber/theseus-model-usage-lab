# Static literal shape context (offline J candidate, #30)

Prospective one-factor extension of frozen I: append syntax-derived literal
shape hints to the unchanged I prompt. The previous archives remain immutable.
No inference, admission, provider change, or billing claim in this checkpoint.

The original related sources are pinned and checked against I's SHA-256.
The extractor emits only declaration location, syntactic name-load locations,
container kind, item count and row arities for omitted direct module-level
literal list/tuple assignments. It does not emit literal values, execute code,
read review labels, or use adjudication. This is not name-resolution, dataflow,
proof of runtime binding, or a completeness claim. Calls, unpacking, and repeated
syntactic stores are not summarized. Shadowing, indirect mutation, and other
binding forms are not resolved. Shape metadata is a distinct derived hint.

On the fixed ranking fixture, `fixture.py:2-35` has eight literal rows of six
items, referenced at line 40. Together with the already retained function,
one can reconstruct the intended fixture counts (8*3+12=36 documents,
8*2+2=18 queries, 8*2=16 ordinary queries) by inspection, not by executing it.
The counts are not added as conclusions to the candidate prompt.

| Arm | Prompt bytes | Total tokens | Historical finding |
|---|---:|---:|---|
| H (archived whole files) | 13739 | 15231 | found |
| I (archived exact excerpts) | 9741 | 15457 | found |
| J (I + shape hint, offline only) | 10002 | unknown | unknown |

J adds 261 bytes (+2.68% vs I), retains a 27.20% prompt-byte reduction vs H.
The old observation is a calibration, not evidence that J improves reasoning
cost or review quality. A prospective paired comparison should keep the same
model, transport, core prompt, settings and target, with no paid fallback;
freeze request and budget before admission. A corrected control and a separate
held-out case are needed before any general quality conclusion.

Reproduce from this directory (Python 3.12 observed):

```sh
python3 -B -m unittest -v test_shape_context
python3 -B calibrate.py /path/to/theseus-session-search-lab > /tmp/shape-offline.json
cmp offline.json /tmp/shape-offline.json
sha256sum -c SHA256SUMS
```
