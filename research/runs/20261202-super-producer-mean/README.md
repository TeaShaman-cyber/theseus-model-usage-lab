# Super VL: producer context on independent numerical aggregation (#32)

2026-12-02; source 81d2b19d1fbb6ce5e6c80acaaf652284b4a1c69e. Synthetic mean aggregation pair independent of the previous Boolean-seconds verifier. Fixed benign fixture, no tools. Four sequential direct NIM requests: defective bare, defective + producer, repaired + producer, repaired bare. Super high reasoning, documented max_tokens 131072, no separate thinking cap. Same task, original numbered source, output schema and generation settings per pair; producer arm adds only the actual producer source. Eight executable numerical controls: old fails unequal-group case, fixed passes all four. This is a new task family, not a held-out real-repository benchmark.

| Arm | Input | Output | Reasoning | API seconds | Verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| Old bare | 433 | 2808 | 2581 | 48.552 | BUG |
| Old producer | 497 | 2985 | 2790 | 26.021 | BUG |
| Fixed producer | 520 | 9053 | 9037 | 84.102 | UNKNOWN |
| Fixed bare | 456 | 8315 | 8299 | 64.932 | UNKNOWN |

All four HTTP200/stop/DONE, untruncated captures, accepted strict shapes. Independent request/dispatch/SSE/journal hashes, usage and numeric witnesses verified. Both defective arms correctly identify mean-of-means error; bare trigger invents count field rather than producer's samples, but same underlying observations independently reproduce error using actual records (old 500, expected/fixed 1). Producer trigger uses actual samples and independently reproduces old 500 versus expected/fixed 333.3333333333333. Both fixed controls abstain; not global clean certification. No improvement in target discrimination (2/2 each). Producer context improved trigger fidelity in this one case, but aggregate reasoning increased from 10880 to 11827 (8.7%), and total output 11123 to 12038. Single samples, sequential order/provider variability; no causal timing or general economic claim. 32 Nemotron and 154 shared tests PASS. Unit inactive/dead exit0; invocation 6b5a777def7745adbf60c89d99514508. No paid calls, DeepSeek unchanged; no NIM dependency or production promotion.

The previous receipt pair's producer-evidence extension is prepared in family_calibration and producer_context.py. Exact controls against prior captures and 17 numbered producer lines verified against pinned source, including matching file hashes at both original and repaired revisions. It was not dispatched in this iteration: independent mean pair was run first as the next completed scientific checkpoint. Original receipt producer contrast remains pending. Private raw records under ~/.local/share/theseus-reviewer-live/nim-producer-mean-20261202; aggregate only in Git. Retain private captures until authorized housekeeping.
