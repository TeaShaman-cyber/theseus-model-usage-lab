# Alice round 3 contribution and reconciliation

Alice's updated original script, relayed report (transcribed from chat), and the cross-check against the frozen Theseus mathematical functions and oracles are preserved here. Attribution and exact script checksum are in provenance.json. Original claims are retained, including the T20 contract error and polynomial domain count; comparison.json records corrections separately.

Reproduce the numerical comparison from this repository with:

    python3 -B research/runs/20261203-fresh-math-review/alice-contribution/compare_round3.py

This executes only the inspected, hash-pinned pure numerical definitions from section E, not the original script's main or prior rounds, or model-generated code. It asserts exact per-input agreement against the original bounded cohort and frozen audit. Alice's o_balance is structurally similar to her target corrected implementation; our independent expanded-index oracle supplies an extra reference. Full independence of all oracles is not established.

The second review is a contributed LLM assessment, not human peer review. No manuscript release; no model calls. Original first-adjudication and terminal evidence are unchanged.
