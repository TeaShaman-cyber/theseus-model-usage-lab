# Usage receipt audit prototype

Research #41. A pure Python audit for JSON usage objects. Explicit schema: chat
(inclusive prompt count; cache read and writes are disjoint prompt subsets)
or anthropic (exclusive input count). A route must satisfy these assumptions
before using this module. Unsupported routes, including Responses, are out of
scope. Explicit zero is a count; absent is unknown. Contradictory aliases and
known impossible sums are invalid; invalid results never expose derived
counts. Unknown fields are retained in a defensive snapshot. The receipt is
a JSON value, with no arbitrary Python objects. No API calls or production integration.

Run python -m unittest discover -s research/cache-audit from repo root.

The total is checked against the sum of all known disjoint components, including
when the total cannot be reconstructed exactly. Exhaustive small-domain tests
enumerate feasible receipts independently of the validator. Run
`python3 -B research/cache-audit/mutation.py` for ten targeted mutations.
A present null, non-integer counter or non-object nested counter container is
malformed, even if another alias provides a number. Provider-specific routes
must verify the inclusive/exclusive contract before selecting the schema.
