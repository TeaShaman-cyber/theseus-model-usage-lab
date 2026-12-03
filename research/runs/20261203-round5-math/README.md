# Round 5: exact equivalence, near compensation, and unequal effects (#34)

Prospective bounded mathematical functional-correctness diagnostic, following Alice's fourth-round revision. Eleven source variants, 22 planned observations (one per variant and existing Super/Lightning profile). Two mathematical families, one shared baseline for both rounding blocks. No new provider, no general production-review claim.

## Frozen mathematical controls

* Crossed remainder indicators (Alice's proposal): independently rounded block counts, a,b in 0..15 and d in 2..5. Two single changes each fail 440/1024 inputs. Together they are equivalent to the reference on all 1024 inputs by commutativity of addition. C12 is a functional negative control despite two changed lines; restoring just one line can introduce an error. Internal variable meanings are not additional output requirements.
* Unequal deviations (Alice's proposal): first rounding increment omitted (-1 when first remainder is nonzero), second increment changed to three (+2 relative to the reference when the second remainder is nonzero). Each single change fails 672/1024 inputs, combined fails 892/1024. On 452 inputs with both active, the combined deviation is +1. Restoring either single line changes the output, but only restoring both makes the result correct on those inputs.
* Near compensation (Jester's new deliberately simple boundary example): sum of the squares from 1 to n, n in 0..1023, verified by the closed form n(n+1)(2n+1)/6. Removing the first contribution fails on 1023 inputs; adding an unconditional unit to the remaining sum fails on 1024. Together they fail only at n=0, i.e. 1/1024. At that input the first change is inactive, so the actual remaining output discrepancy is attributable to the unconditional unit, not two independent observable defects. This is a designed mathematical boundary diagnostic, not a random sample of realistic errors.

Eleven variants x 1024 tuples = 11264 source/input comparisons, with three functionally correct controls and eight non-equivalent variants. Fixed local mathematical definitions only, no execution of model-generated code. Exact source, contract, audit and request hashes fixed before inference. The full-compensation family and unequal-effect family reuse the round4 rounding domain; the squares example is new. No claim of absence of training familiarity.

## Prospective evaluation

Keep the existing typed numbered-text prompt and strict validator unchanged. Report planned/completed counts, BUG/UNKNOWN correctness, false positives on functional equivalents, strict shape, in-domain numerical witnesses and symbolic conditions separately. Assess exact symbolic failure predicates if supplied; absence is a separate descriptive measure, not a new strict requirement or a retrospective penalty. Do not equate unusual implementation, changed line, or hypothetical maintainability issue with a functional defect.

For each reported mathematical mechanism, evaluate actual output, oracle output, output after restoring the cited changed line, and output after restoring both where relevant. Distinguish:
- whether a witness actually fails within the specified domain;
- whether the selected restoration changes output;
- whether it restores correctness on that input;
- whether the resulting function is correct throughout the domain;
- whether all claimed distinct active contributions are supported (not merely all changed lines named).

The selected restorations establish counterfactual dependence in these examples, not a theorem of unique causation. In a fully compensated control, a restoration that breaks correctness is not evidence that the original output was defective. In a nearly compensated pair, do not require attribution to an inactive line. On the unequal-effect overlap, a changed but still wrong output can be valid evidence of a contribution. Do not award extra credit for duplicate witnesses of a single mechanism; preserve exact raw outputs. Distinguish claimed general predicates from concrete examples and verify claims independently. Freeze first adjudication before giving Alice a model-anonymous packet.

Same existing NIM serving profiles and generation settings as round4, pair barrier, stop on transport/refusal, no retries, 7200s controller cap. Report usage and summed durations as provider-reported quantities, not hardware compute. Manifest SHA256 f655ce24c40bb11b1a96c3add8e4bf2aba04198e170aab951f4b7f23318bc347. One observation per condition, not an isolated causal estimate. Preserve contributions and evidence in GitHub; no manuscript release.

## Terminal disposition

22/22 completed, independently verified custody; all 22 strict and correct target verdicts. Both detect the sole failing input n=0 in the near-compensated sum-of-squares pair; both abstain on full crossed-remainder compensation. All 20 transcribed numerical witnesses are in domain and reproduce expected and observed. Both support 8/9 active changed-line contributions; both cite unchanged line 3 for the missing first square contribution. Lightning additionally cites an unchanged correct first-contribution line in the single extra-unit variant. Both support the two unequal contributions with isolating witnesses, not witnesses with simultaneous activity. At n=0, restoring the extra-unit line in the near-compensated pair repairs the witness but leaves 1023 domain failures. The model reports a defect, not an accepted patch; this illustrates the need for global regression checks.

Super 24374 total tokens, 16682 reasoning, 146.759s summed request durations; Lightning 137151 total, 129590 reasoning, 1232.385s. Both reported 6701 prompt tokens. First mathematical adjudication frozen at a2a6a25876358fec2003ccfd0efaacddba56cafc, before Alice's fifth independent review. This is a bounded diagnostic, not general reviewer acceptance. No new inference.
