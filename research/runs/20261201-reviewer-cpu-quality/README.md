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
