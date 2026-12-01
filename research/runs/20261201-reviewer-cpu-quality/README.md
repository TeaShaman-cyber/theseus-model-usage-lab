# Small CPU model reviewer transfer (#30)

Prospective source 7fb0862cec4e3338aa1d86e67d708e5d9c973398, run
46576549271. Existing exact public Dreaming Worker verify_trace.py
historical pair, pinned in packet.py. Same contract/rubric, whole source,
three arms: direct (plain client through same relay), native (identical user
prompt plus actual native DSH rc.5 system/session messages), numbered
(native plus numbered display and instruction). Same output cap 768, greedy
seed42, same model weights within model, single local HTTP request per arm,
no tool use or retries. Two independently pinned CPU models, no paid API.
Direct/native contrast measures native context/runtime as a package; it does
not isolate all possible evidence selection, grammar, or tool-use benefits.
Numbered arm has longer input. Fixed order, one sample per cell, same historical
pair, not independent holdout; no causal generalization across tasks/models.

Independent original witness (existing test_packet.witness): normal numeric
controls 0 and 1.25 pass on both revisions. Boolean True/False accepted by a
and rejected by b. Exact aggregate/curve code, synthetic receipt with trusted
constants/digest stub. Fixed b is control only for this known defect family,
not globally clean. Gold not included in prompts. Strict existing accept_review
applied to all arms. No model judge, no automatic repair or gate change.

Qwen2.5-0.5B Q4: artifact 15453490689, ZIP SHA256
8d0685031a81b174d456f24c174970e0290e8e9f5ffd54ed950485648fc2083b.
All six receipt pins, caps, wire hashes and validator outcomes checked.
Direct 0/2 complete (both length), native 2/2 complete, numbered 2/2 complete;
all 0/2 accepted, no confirmed target-family detection. Native unnumbered
raw answers identical across original/fixed. Direct copies/repeats input
schema instead of required findings. Native answers prose, invalid JSON.
Input/output totals direct 3489/1536, native 3771/74, numbered 4657/53;
wall seconds 65.684/33.776/35.577. Completion benefit does not imply semantic
quality or cost-effectiveness. Phi4 job still in progress at this archive;
no results claimed. 103 tests both VMs and four non-model CI checks passed.

## Final readback (2026-12-01)

Both matrix jobs completed successfully. Phi-4-mini Q4 artifact 15452818812,
ZIP SHA256 d42735cb5aaf0a47bc3201d6e5c5495fefb8d68f4b98c80e64a9268e88a4745f.
All twelve rows independently checked against reconstructed prompt/source
pins, one request, captured-wire verification flag, sampling settings and
strict validator replay. Phi4 direct and native both 0/2 complete (length),
numbered 1/2 complete (fixed case); all 0/2 accepted. Input/output totals
3389/1536, 3698/1536, 4267/1196; wall seconds 324.573, 339.666, 286.886.
Neither model identified the known boolean-seconds defect in any arm.
Phi4 direct copies evidence schema; native describes checks and incorrectly
calls intended assertion rejection a defect. Numbered original reports
correct existing checks as broken, exceeds three findings, hits output cap.
Numbered fixed invents eligible <= full hits requirement and claims absent
curve validation despite point(p) in loop; duplicate claims and incorrect
anchors. No confirmed new defect. These are source-based manual assessments,
not exhaustive semantic scoring of every truncated sentence. Qwen's shorter
native responses are invalid prose, not successful reviews. In total 5/12
complete generations, zero strict accepted; seven length-limited. All six
CI checks passed on execution head. No inference retry, no paid API use.

Conclusion: native context altered generation behavior, not demonstrated
quality improvement. Same model weights and provider cap within each model;
input size and actual generated tokens differ, so not matched realized compute.
Fixed control only for known defect, one pair and one run per cell. Earlier
small-model ROI studies are not a matched baseline. Next prospective contrast:
plain source instead of JSON serialization and shorter task/response contract,
then test evidence selection or constrained generation separately; do not
promote reviewer or weaken acceptance based on this pilot.
