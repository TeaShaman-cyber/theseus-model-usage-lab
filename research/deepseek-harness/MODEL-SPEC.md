# DeepSeek-V4.1-Flash-1017: model-specific review operating facts

Read before designing or interpreting any #30 experiment. 2026-12-01.
This is a research continuity reference, not a change of live settings,
spending authority, required QA, or permission to launch inference.

## 1. Model, provider and harness are different layers

FACT (author model card): 1017 is an update of V4.1-Flash. Recommended
sampling is temperature=1.0, top_p=1.0; context 1M; max_tokens >=256K.
These are model recommendations, not guaranteed provider availability,
nor an obligation to spend that budget. The base architecture is a 552B
MoE backbone, 8B active at prefill and 16B at decode. Active parameters
are computation counts, not the memory needed to store all experts.
The 4 GiB CPU reviewer VM hosts the harness, not the model weights.

FACT (DeepInfra model-specific guide): full context 1,048,576, advertised
maximum output 393,216; omitted max_tokens defaults to min(65536,
remaining context). Thinking tokens are billed as output. The provider
supports named effort none/minimal/low/medium/high/xhigh/max; none turns
thinking off. Its public schema was independently read from the reviewer
VM: generic max_tokens validation permits up to 10000000, which is not
evidence of an effective model output limit above 393216. No inference
was performed to probe those larger limits. Exact internal effort mapping
at DeepInfra is UNKNOWN. Do not equate its low label with a token count.

FACT (reference encoder): the model uses an effort prefix with integer
1–100, default high=75, low=50, max=100. This is a conditioning value,
not a hard token allocation. The prefix is rendered at conversation start.
Do not infer that the third-party serving backend implements identical
mapping or that low means short generation. The first-party API's
documented controls and ignored sampling fields apply to that API,
not automatically to DeepInfra.

FACT (local source at 6593643): native DSH process 0.2.2-rc.5, verified
with --version. The research profile explicitly disables llm-deepseek
and uses llm-pi-ai/OpenAI-completions with DeepSeek compatibility through
the local relay. This is official native harness execution, not the
first-party API adapter. The local profile advertises 262144 context
and 2048 output by default; historical.agent replaces the output cap
for each experiment. The latest completed numbered pilot used 65536
both locally and on the wire, low effort. Its 120/600/610s response
clocks, 45s socket timeout, 620s native idle and 650s process bound,
720s systemd unit limit and 32 MiB capture bound are local experimental
limits, not model specifications. Do not silently raise or lower them.
If a future experiment needs 256K output, reconcile all these layers,
actual throughput, byte bounds, cost and explicit authorization first.
Use detached bounded systemd execution and terminal readback, not a
long-lived interactive SSH call.

## 2. Reasoning and tool protocol

FACT: thinking and final answer are separate channels. The reference
encoder strips old reasoning by default without a tools declaration,
but retains current-turn reasoning across tool results; with tools
declared it retains earlier reasoning too. DeepSeek first-party
thinking API requires full prior reasoning_content on tool-enabled
subsequent requests, including turns with no tool call. Missing history
can cause HTTP400 there. Do not strip or summarize this required protocol
state to save tokens. DeepInfra round-trip semantics and the pinned
pi-ai multi-turn translation must be verified before extrapolating
first-party behavior; current successful numbered arm had no tools.
Keep private raw reasoning out of public issues and Git.

FACT: the author supplies Python reference encoding and deepseek-recipe
for message/stream translation; inference, tool execution and HTTP
transport are separate responsibilities. No new custom parser needed
merely because reasoning is lengthy.

## 3. Prior measurements (do not rediscover as a regression)

Read ../runs/20261201-reviewer-reasoning-contrast/README.md and
../runs/20261201-reviewer-numbered-pilot/live-aggregate.json.
Earlier 2048/8192 caps produced no final. Explicit thinking off produced
zero reasoning and a rejected/false-positive finding; missing producer
evidence was a confound. Default provider cap omitted, low effort:
35531 reasoning +366 other output, two independently reproduced
findings, 255.507s. Latest numbered control: 61057 reasoning +447 other
output, 538.323s, strict acceptance PASS, three reproduced behaviors,
known ETag family missed. Historical telemetry counted 4135 API
observations and 1317109 reasoning tokens (not a representative
per-task distribution). One call per arm; no causal claim.
High reasoning share and long active streaming are NOT defects.
Reasoning tokens are already part of completion tokens; do not add them
twice. Distinguish length termination, timeout, transport failure,
accepted syntax, semantic witnesses and actual review coverage.

## 4. Review research implications

The parent V4.1 authors evaluated instruct benchmarks at maximum effort
with large context and varied scaffolds, including DSH Minimal; 1017 card
reports updated agentic results, with Claude Code on Terminal-Bench 4.0
and Mini-SWE-V2 on DeepSWE v1.1. Those are author-reported coding
benchmarks, not our review precision/recall or Codex parity.
Preserve adequate thinking by default in meaningful reviewer research.
Use Repo Search, Kusto, CodeQL, producer/contract evidence and exact
line anchors to improve evidence quality, not to force shorter thinking.
Primary outcomes: reproduced actionable findings, missed targets,
false positives, coverage, completion; latency and cost are separately
measured economic outcomes. No arbitrary reasoning-ratio threshold.
Any reasoning-effort or budget contrast is a distinct hypothesis,
not a repair justified merely by the ratio of reasoning to final text.

## 5. Primary sources and provenance

- Author [1017 model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/README.md),
  HF revision verified via model API; raw README SHA256
  b72b796e4f4c739eca5d0ad360a7679b39118ca7eb64891f7151a527b292c42a.
- [1017 reference encoding](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/blob/08c8657f02291e11b6f6b63e0e16014f8e748518/encoding/README.md),
  raw SHA256 a34a5ca98c65e5b5b2bedd693cc2e18e732fe50192723fb6937ae07219c23739.
- [Parent model card](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash)
  and [technical report abstract](https://arxiv.org/abs/2609.19969).
  Report full text not audited here.
- [DeepInfra 1017 API guide](https://deepinfra.com/blog/deepseek-v4-1-flash-model-overview-integration)
  and [provider benchmark guide](https://deepinfra.com/blog/deepseek-v4-1-flash-api-benchmarks).
- [DeepInfra public schema](https://api.deepinfra.com/models/deepseek-ai/DeepSeek-V4.1-Flash-1017/schema/openai-chat-completions),
  fetched 2026-12-01 from reviewer VM, SHA256
  fa22967e09c4506f53900fc84c13b990d25a3776fda99c1dc04377e9ace5a69b.
- [First-party thinking API](https://api-docs.deepseek.com/guides/thinking_mode/).
- Installed harness pin and upstream source distinction in [README](README.md);
  [current upstream streaming docs](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/llm-streaming.md)
  are not proof of behavior of the installed rc.5.
- Exact local config: live.patch.yml, historical.py, and
  ../runs/20261201-reviewer-numbered-pilot/run.py.txt at 6593643.
