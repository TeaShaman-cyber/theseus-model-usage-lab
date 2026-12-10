# Source-coverage document pilot (#23)

One independent authored fictional festival collection: 25 declared source
records, 24 available text files, one unavailable current tariff. Four
questions: supersession, missing source, conflicting equally ranked
revisions, and ambiguous hall. Fixed typed scope and source roles.
Both arms receive the same complete inventory; full reads all available
bodies, selected reads every relevant available rate and usage body,
including superseded and conflicting revisions. Unavailable bodies are
declared, never fabricated. COVERED means declared source availability,
not semantic agreement. The selector does not choose answers.
Eight focused RED/GREEN tests. Ground truth authored separately from
selector. No natural-language classifier, external data, real permissions
or learned order. Scope/role metadata and inventory completeness are
assumptions of this synthetic experiment.

Local retrieval experiment: 31 randomized paired warm reads per task,
includes inventory clone, selection, file reads, body SHA256 verification
and assembly; excludes fixture generation, metadata discovery, full API
serialization, remote I/O and inference. Actual file opens for acquisition
and bytes read are counted; verification reads outside timing not counted.
Same exact assembled bodies checked against frozen plan. Timing medians
are descriptive, not production throughput.

Freeze plan and runner before any inference. Four paired independent
fixed requests (8 max), DeepSeek 1017, automatic subscription-only
NanoGPT, low requested effort, output cap 1024. Same instruction,
inventory and question; only supplied document bodies differ. Exact
answer and source IDs checked, including all three uncertainty cases.
No tool execution, private data, retry, paid fallback or production
change. Report failures as observed, do not repair model answers.

## Observed results

| Arm | Exact responses | Input tokens | Output tokens | Sum model seconds |
| --- | ---: | ---: | ---: | ---: |
| Full | 4/4 | 10362 | 569 | 14.745 |
| Selected | 4/4 | 7888 | 524 | 11.972 |

Eight complete HTTP200/DONE/stop streams and exact responses, including
all three uncertainty cases; no tool calls. Input reduction 23.88%.
All eight explicitly reported cached_tokens=0; same-key billing readback
matched input/output, zero monetary cost and 18250 observed quota units
combined. One realization per arm; upstream and effective effort unknown.

| Warm local acquisition across four tasks | Full | Selected |
| --- | ---: | ---: |
| File reads per pass | 96 | 16 |
| Document body bytes | 11976 | 1969 |
| User-context bytes | 28874 | 17590 |
| Sum per-task median ns | 1917277 | 555455 |

Body reduction 83.56% is not model-input reduction: both arms retain the
same complete inventory and instruction. Local read measurements exclude
remote I/O and metadata discovery. No general wall-time claim. In this
collection, metadata occupies a substantial share of context; investigate
a lossless scoped inventory with explicit coverage evidence rather than
blind removal. The model still resolves semantic disagreements; the
typed selector establishes availability only under the declared inventory.
Unknown scope, omitted manifest entries, inaccurate role classification,
and unsupported semantic dependencies are not solved. This is a fixed
synthetic pilot, not natural-language routing or learned acquisition.
No runtime change, raw SSE not retained, digests are recorded observations.
No production promotion. Eight tests passed on both VMs.

Frozen inputs verified by exact Git commit on reviewer VM; sanitized
results transferred to primary VM, hash and all eight receipts checked.
