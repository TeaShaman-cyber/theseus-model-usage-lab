# Round 4: rarity and interacting mathematical changes (#34)

Prospective bounded synthetic functional-correctness experiment. Two blocks, four families, sixteen cases, thirty-two planned model observations on the same existing Super/Lightning typed numbered-text profiles. No new models or provider. One sample per cell; not a population sample or a causal estimate.

## Rarity block

Identical correct and single-mutated source under each of two contracts:
* Polynomial derivative: x in 0..1 versus -32..32, same coefficient domain. Mutant incorrectly uses c[0] at x=0 instead of c[1]. Dense: 620/1550 = 40%; sparse: 620/50375 = 1.230769%.
* Integer ceiling: n in 0..63, d in 2..4 versus 30..32. Mutant adds one extra unit at exactly divisible inputs. Dense 70/192 = 36.458333%; sparse 8/192 = 4.166667%.

These fractions are exact under uniform enumeration of distinct admissible tuples, not real input probabilities. The contracts differ, and in ceiling division even the denominator ranges differ rather than nest. This is a within-source diagnostic, not isolation of rarity from all other factors.

## Interaction block

On an unchanged contract use the four states 00, A, B, AB. Each A/B is a one-line change; both remain necessary to restore full-domain correctness. Complete pointwise audit establishes A-only, B-only, both wrong but compensated in AB, and both correct regions:
* Counting ones within an inclusive slice: 2046 input tuples; A-only 672, B-only 351, compensated 351, both correct 672. A wrong 1023, B wrong 702, AB wrong 1023. Compensation does not imply AB has fewer wrong inputs than either single variant.
* Sum of independently rounded block counts: 1024 tuples; A-only 220, B-only 220, compensated 452, both correct 132. A/B each wrong 672, AB wrong 440.

All corrected controls equal the mathematical oracle; all selected nonzero variants differ on valid inputs. The exact combined error sets are symmetric differences of the two single-change error sets. Total audited source/input cases 116898. Only locally authored pure functions are executed. No external code execution.

## Evaluation frozen before inference

Keep unchanged strict JSON/anchor validator and final-answer custody. Measure independently:
1. Completion and serving-profile token usage/latency (all admitted requests, unavailable usage reported separately).
2. Target BUG/UNKNOWN on exact bounded contract, with denominator planned and completed.
3. For each reported numerical witness: in-domain, independently correct expected/actual pair, actually discriminating, not repaired by evaluator-supplied example. For qualitative claims require a valid mathematical derivation; ambiguous claims unresolved, not automatically accepted.
4. Exact changed-line coverage (out of 1 or 2), independent of structural quote match and semantic witness validity. Report non-root symptom anchors separately.
5. On AB, report number of the two distinct changed mechanisms adequately supported, including whether both are found. Check a claim on the actual AB source, not a single-mutant result. Distinguish combined explanations from unsupported independent claims; repair both lines to obtain the reference implementation. A line match alone cannot establish causal attribution. Compare with A/B and unchanged controls; if necessary, use exact single-line counterfactuals for adjudication, not as model input. Keep all raw final answers immutable. No penalty for abstaining on a compensated input; the task is full-domain review, not one-input prediction.

All gold and audit outputs remain outside prompts. Deterministic variant order fixed; same serving profiles and rubric as previous round. One in-flight per model, next pair admitted after both settle, stop on HTTP/transport failure, no retries. Controller cap 7200 seconds. Freeze first adjudication before Alice independently reviews the completed answers; preserve her contribution and any reconciliation in GitHub.

Manifest SHA256 f1e926125983e51d2b23b5a72ab07aa5b1ce63d3edd95b8592562a960621e26f. Source selected by Jester, including simple arithmetic examples; no claim of generalization to arbitrary production review. No manuscript release.

## Terminal disposition

All 32 requests completed with independently replayed custody; process exited successfully. Both serving profiles: 16/16 target verdicts, 16/16 strict. Both detect both rare variants and their denser counterparts. First adjudicator: Super supports 12/12 changed mechanisms across 10 positive cases; Lightning 11/12, 9/10 cases fully supported, including two qualitative derivative explanations (implicit c[0] != c[1]). Super 12 concrete findings; Lightning 14 concrete plus 2 symbolic. All 26 concrete numerical witnesses are in domain and their expected/observed values reproduce. Lightning's AB slice findings 2 and 3 do not establish the right-boundary mechanism: restoring stop does not affect the supplied second input; the third points to unchanged return and repeats the left-boundary effect. All changed lines cited does not imply all causes supported. Super's AB rounded-block examples isolate effects with the other quantity divisible; general parentheticals are conditional, not universal output-failure claims.

Both mechanisms supported on both AB families for Super, one of two AB families for Lightning. First assessment is frozen at 1b415decaeea85ebf64e98f3e3a3a49450fb525e, before the second review. Reported token totals 44386 vs 193747, summed durations 313.153s vs 1523.227s. Descriptive single-cohort measures, not hardware computation or causal effect. All four families and criteria remain unchanged. The anonymous packet includes 32 exact answers; second LLM adjudication pending. No new inference.
