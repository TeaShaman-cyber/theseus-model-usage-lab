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
