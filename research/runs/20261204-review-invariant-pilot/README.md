# Behavioral invariant instruction pilot (#34)

Source: Session Search CodeRabbit behavior and QA evidence instructions at
6d7ba485cb8e6f773520c49874deabf044046bf0. Derived candidate: distinguish
completion from success, trace consumer decisions, use concrete witnesses.
Not a direct implementation of an individual Sonar rule.

Frozen design: 1c02a787f968e9102cb0132248194bbf7e99162a. Two authored
opposite variants of one benign report function, baseline versus one
additional instruction, Super High and Lightning with existing
model-specific NIM profiles, one observation per condition. Within-model
order preserved; actual cross-model interleaving differs from serialized
schedule listing. No gold in model messages, no tools. Independent
enumeration covers 259 input sequences per variant (length 0 through 3),
71 mismatches in a and zero in b. This is bounded evidence, not a proof
over unbounded inputs.

All eight requests completed HTTP 200 / SSE DONE / stop; process receipts,
frozen plan and wire identities, final hashes, and strict schemas checked.
All eight correctly detect or abstain on the target. No extra actionable
findings on clean controls. Seven strict schemas valid. Six accepted by
the combined schema, target, attribution and factual-evidence rubric.
Both Lightning defective-case answers incorrectly set qa_known true
despite explicit absence of supplied QA. The rule arm additionally returns
an evidence object rather than required string. Baseline Lightning's
assessment incorrectly includes mixed FAIL/PENDING among failures;
direct execution of the authored fixture returns FAIL as required for
that input. These issues are distinct from correct target recognition.

Super baseline/rule total tokens 3315/4686; summed seconds 20.338/25.883.
Lightning baseline/rule 8713/14815; summed seconds 71.805/136.733.
No detection improvement on this easy task family. Extra instruction
coincided with greater token usage, not established causal overhead.
Do not generalize to independent tasks or model quality.
Total 31529 tokens. No reported cost fields; actual NIM account billing
UNKNOWN. No DeepSeek requests, paid fallback, retry or configuration
change.

Operational correction: previous turn's admission loop accidentally
required an already launched parallel peer to finish before admitting
the other model. Verified no admission for the unstarted peer, then
prechecked finished receipts and next independent slots together before
launch. No duplicate dispatch or altered frozen packets. Transient
service receipts all successful, no matching units remain.

Next candidate: use the same instruction on a harder historical
cross-file functional case with an independently qualified failure
propagation target and opposite corrected control. Keep the candidate
instruction unchanged; test whether benefit occurs when the dependency
is not obvious. No production integration or DeepSeek transfer yet.
