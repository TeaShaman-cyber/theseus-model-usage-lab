# Held-out cohort ↔ automated intake reconciliation — 2026-12-10

Issue #39. This receipt reconciles the already-frozen held-out cohort with the later metadata-only intake automation. It does not select a new cohort and does not change the frozen cohort JSON.

- The two Dreaming Worker frozen cases are present in the deterministic PostHog candidate pool by exact repository, PR number and reviewed SHA; comparator comment IDs and paths agree.
- The two Session Search frozen cases remain on the native GitHub fallback because the existing PostHog Session Search source does not expose inline pull-request comments. No new warehouse source was added.
- Historical comparator bodies were not read by this reconciliation.
- This reconciliation performs zero model calls.
- At the time of this receipt, three of the four frozen cases already have terminal execution receipts on the live cohort branch; the remaining Dreaming Worker PR212 case is still pending.
- PostHog remains discovery-only; GitHub exact identity and deterministic witness/adjudication remain authority.

This preserves the original pre-inference freeze while making future candidate intake reproducible without Signals Scout, PostHog SDK, or new PostHog ingestion.
