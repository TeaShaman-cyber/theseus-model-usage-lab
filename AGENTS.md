# Model Usage Lab development

Read README.md, ROADMAP.md and the owning research issue. This is a research lab, not a production model control plane. Preserve exact model/source identities, negative results, public-only fixtures and reproducible receipts. Do not infer research acceptance from green CI.

For new reviewer runtime code in src/reviewer/, use pinned native SpecD (tools/specd/install; Node 22), proposal/spec/verify/design/tasks before implementation, requirement-linked tests, native archive, and exact-base diff QA. Run tools/dev/check; for candidate commits set SPECD_DIFF_BASE to the exact base SHA. Advisory CRAP and Sonar reuse the same measured coverage. Existing legacy research/integration suites retain their separate scopes. No model output grants merge authority. Prefer linear readable code without gaming metrics.
