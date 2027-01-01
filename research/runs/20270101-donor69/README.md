# donor69 — What transferred after multiplication training?

[Research question #69](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/69) · [Earlier two-digit panel](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/69#issuecomment-8255975148) · [Download the original evidence and code](donor69.zip) · [Scores](scores.csv) · [Time to first boxed number in tokens](length.csv)

## Decision

Keep [the GRPO checkpoint](https://huggingface.co/puravmanot/qwen3-0.6b-three-digit-multiplication-grpo/tree/4a3ee6b3b8fae52cd28922a97c14c12580efc136) as a reference for written multiplication. Reject a claim of error-free multiplication across these interfaces. Leave weight transfer and further training pending a test of the mechanism. Neither was performed here.

## Paired observations

These are whole-answer counts. Each entry gives **correct / wrong numeric / no answer accepted by the parser**. The last category includes unfinished calculations and extra text. It cannot be counted as a demonstrated arithmetic error.

| Probe | [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca) | GRPO |
|---|---:|---:|
| Two digits, equation prefix, completed answers | 32 / 16 / 0 | 33 / 15 / 0 |
| Three digits, equation prefix, 16 new tokens | 1 / 9 / 6 | 1 / 5 / 10 |
| Three digits, prefilled box, 16 new tokens | 1 / 10 / 5 | 0 / 5 / 11 |
| Three digits, written solution allowed, up to 512 tokens | 9 / 7 / 0 | 16 / 0 / 0 |
| Country capitals, first completion | 8 / 0 / 0 | 8 / 0 / 0 |

For example, the GRPO model returned **255390** immediately for 306 × 835 and **255510** with working space. The second answer is correct. The longer condition changes prompt and available tokens together. These observations cannot establish which change caused the improvement.

The 24 previously selected two-digit pairs were tested both ways. Both models got 13 pairs right in both orders. The trained model fixed 37 × 94 and 47 × 88, lost 37 × 84, and still gave 3498 for 38 × 91 (correct 3458). All five initially unfinished two-digit responses were replayed with a longer allowance. The first 16 tokens matched. Use the last row per (mode, a, b, model) in scores.csv. The current base export agrees with 47 of 48 past answers. For 43 × 89, the historical 3917 and current 3947 are both wrong.

### Within the same written solutions

Post hoc counts from [length.csv](length.csv) using the first closed numeric box. Each cell gives correct answers / completed boxes out of 16 traces. First and last numeric boxes agreed in all 32 responses. These are cuts of existing traces, not new instructions to work faster.

| Tokens available | Base | GRPO |
|---|---:|---:|
| 192 | 7 / 12 | 0 / 0 |
| 256 | 9 / 15 | 13 / 13 |
| 512 | 9 / 16 | 16 / 16 |

Median tokens to the first boxed number rose from 166.5 to 248. At 256 tokens the trained version already has four more correct answers. Shortening the output may remove useful work as well as formatting. Neither the 16 successes nor the eight capital completions establish general reliability.

### Weight comparison and diagnostic cases

Across 596,049,920 shared parameter positions, 50,550,252 BF16 values differ. After the same Q8_0 export, 2,041,115 dequantized values differ. Quantization also introduces differences at 2,023 positions previously equal. None of these counts identifies a causal skill module. The base output projection exactly duplicates its embedding, so it was counted once.

After the shared answer prefix 34, the margin of the correct third digit over the highest-scoring alternative moved from −0.703 to +1.241 for 37 × 94 and from −0.314 to −1.221 for 38 × 91. These are selected diagnostic cases. The instrumented and ordinary executables agreed on the complete next-token score vectors. The local instrumentation binary is excluded. Its fingerprints, observation code and four measurements are in the archive.

## Scope and reproducibility

- Run on 2027-01-01 UTC. Fixed [llm.asm revision](https://github.com/alesha-pro/llm.asm/tree/5b46b2a524a73103a292362ee23343612e5e96ad), CPU, greedy decoding, matched Q8_0 exports. The author's BF16 sampling protocol differs. Sixteen three-digit problems were sampled with seed 690104 from the [published test split](https://huggingface.co/datasets/puravmanot/three-digit-multiplication/tree/850a2425df7ae9ae4d73ffa332077b23938c56e7). Training and validation overlap was checked in both orders. Swapped probes are dependent. The equation-prefix three-digit probe was added as a format check.
- The model was asked about the comparison before testing and received the results afterward. Its suggestions concerned new cases, format and token allowances. No private dialogue is included. Only synthetic benchmark outputs are archived.
- Verify with `sha256sum -c SHA256SUMS`. To recount without weights or network access, run the commands below from this directory. The original bundle contains 29 entries including the Python harness, frozen schedules, numerical data and instructions in Russian. Full inference needs the separately built engine and model downloads. The archive excludes weights and executables.

```bash
work=$(mktemp -d)
python3 -m zipfile -e donor69.zip "$work"
(cd "$work" && python3 score.py > recount && diff -u report recount)
diff -u --strip-trailing-cr scores.csv "$work/scores.csv"
diff -u --strip-trailing-cr length.csv "$work/length.csv"
```

**Next test.** On fresh held-out products, hold the token allowance and final-answer format fixed. Compare ordinary working with a place-value scaffold and a length-matched control. Record the first incorrect partial product, carry, sum or final transcription separately. A gain that disappears under these controls would weaken the case for transferring a specific computation strategy.
