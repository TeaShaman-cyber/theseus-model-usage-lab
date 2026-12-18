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
