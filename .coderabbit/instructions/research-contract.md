---
id: model-usage-research
name: Model Usage Lab research evidence
paths:
  - "research/**"
  - "qa/**"
  - "tools/**"
  - "scripts/**"
  - ".github/workflows/**"
  - "README.md"
  - "ROADMAP.md"
---
Use README.md, ROADMAP.md and the applicable preregistered study as the research boundary. Review experimental changes against their stated hypothesis, controls and reproducible evidence, not merely code style.

- Preserve exact model/provider route, revision, input and receipt provenance, UTC coverage and resource budget. Unknown usage is not zero; HTTP success is not model-quality success.
- Check matched comparison budgets, independent holdouts, absence of answer leakage, and separation of deterministic checks from stochastic model judgments. Preserve negative and inconclusive results.
- Distinguish research acceptance from CI success and correlation from causation. Do not invent causal explanations, test results or model metrics.
- Keep raw private sessions, credentials, billing/account data and private trace IDs outside public research artifacts. Use public or synthetic evidence only.
- Follow existing repository QA; reuse test assertions, measured CRAP and SpecD where applicable. Do not create a new gate or request paid model work.
