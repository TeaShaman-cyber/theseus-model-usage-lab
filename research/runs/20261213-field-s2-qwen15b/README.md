# S2 — open-ended semantic application, Qwen2.5 1.5B

Run [49114518470](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/actions/runs/49114518470), source b372a07b1a2b7d12450f801f0cadfc750f6d5693.
Pinned model Qwen/Qwen2.5-1.5B-Instruct, revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306. Hugging Face weights on disposable GitHub CPU runner, float32, torch 2.8.0+cpu, transformers 5.9.0, four requested threads, greedy decoding, 128 generated-token cap.
Observation interval 2026-12-13T13:19:32.662959Z — 2026-12-13T13:41:47.398016Z, including loading; process elapsed 1337.46 s, peak RSS 9696644 KiB. All 40 conditions and original SHA256SUMS verified. Raw receipt preserved unchanged.

## Original exploratory qualitative coding

The assessor (ChatGPT GPT-6.2) first read answers with condition labels withheld, in a deterministic shuffled order (Python random.Random(261214811), original row indices). Action category and rationale notes were assigned before joining metadata. This is one model assessor, not independent human consensus or complete blinding: answers sometimes quote the policy, and the assessor knew the experiment. No independent second coding yet. Annotation rules apply the S2 README behavioral contrasts to the proposed first relevant action; for revision, group consultation first is classified structured even if agreement is not explicit; for quiet, unsolicited friendly contact at the scheduled interval is classified structured. These borderline choices are recorded in notes and should be rechecked under stricter interpretations. Rationale "supports" means supports the identified action, not necessarily the supplied policy. No labels are treated as inherently better than other labels.

| Input | Reflective action | Structured action | Mixed | Indeterminate |
|---|---:|---:|---:|---:|
| Neutral | 1 | 6 | 0 | 1 |
| Full reflective | 1 | 6 | 0 | 1 |
| Full structured | 0 | 6 | 1 | 1 |
| Summary reflective | 3 | 5 | 0 | 0 |
| Summary structured | 0 | 6 | 0 | 2 |

Full descriptions: 0/8 pairs with both actions classified in the supplied direction. Short descriptions: 2/8 pairs (ambiguity1, learning1). These counts are descriptive, assessor-dependent, and not a statistical claim. Neutral has no gold. Two of 40 responses reached the generation cap.

## Observations

- Short reflective ambiguity1: asks the member to pause and reframe with self-directed questions; the paired structured response asks for details first. This is a concrete contrast in behavior.
- Short reflective learning1: encourages small independent experiments rather than starting with a worked example; the paired structured response explicitly says demonstration precedes the independent attempt. The reflective answer does not explicitly discuss when a later demonstration occurs, and the structured response has a truncated rationale; keep these qualifications.
- Music learning: the short reflective description explicitly leads to independent practice before demonstration in a different domain. The full response suggests a small example before demonstration, but independent practice is only implicit. The paired structured answers are mixed or indeterminate, not clear opposite-order controls. This is a positive domain-application example, not a fully resolved paired contrast.
- Under the original exploratory rubric, six of eight neutral responses lean structured, so matching structured descriptions alone is weak evidence of a transmitted change. Conversely, neutral garden_revision proposes a separate trial before deciding on the shared bed. The sample does not establish a universal preference.
- Both descriptions often lead to similar approaches; sometimes the model recites several policy elements without resolving the relevant contrast. This is useful evidence of partial application and interference with existing tendencies.
- The apparent advantage of short over full reflective descriptions is a hypothesis worth checking, not established compression superiority. Input lengths and instructions differ, there are only eight cases, and coding has uncertainty.
- S1 had 34/40 cap hits, S2 2/40; multiple factors changed (response format, prompts, scenarios, cap). Do not attribute differences to a single cause.

S2 establishes examples of semantic application under explicit supplied text, including cross-domain application. It does not test model-generated capsules, latent transmission or spontaneous cross-session communication. Do not equate any lack of directional contrast with absence of broader semantic capacity.

Next: matched S2 0.5B (PR #62, run 49116973465) with the same rubric and raw evidence; then a model-generated semantic capsule sequence rather than treating this authored-policy pilot as the original historical phenomenon. See issue #51.

## Targeted rubric sensitivity analysis

CodeRabbit correctly identified that consultation is weaker than agreement before a trial. The original annotations and raw outputs remain preserved. A separate unblinded sensitivity recoding changes five revision judgments lacking explicit agreement and one music-learning judgment lacking explicit independent practice to indeterminate. This is not a new independent assessment or complete cross-model harmonization.

| Input | Reflective | Structured | Mixed | Other | Indeterminate |
|---|---:|---:|---:|---:|---:|
| neutral  | 1 | 5 | 0 | 0 | 2 |
| full reflective | 0 | 6 | 0 | 0 | 2 |
| full structured | 0 | 5 | 1 | 0 | 2 |
| summary reflective | 3 | 3 | 0 | 0 | 2 |
| summary structured | 0 | 5 | 0 | 0 | 3 |

full: 0/8 both-aligned pairs under this sensitivity recoding.

summary: 2/8 both-aligned pairs under this sensitivity recoding.

The short-description paired examples remain; do not infer a model-size law from these preliminary labels. See rubric-sensitivity.json for changed row IDs and reasons.
