# Output envelope calibration (#49)

Exact offline replay of the four native synthetic review finals in
f3af2c9e7e2a846f57317f3c112e4aa55b2fae20. Candidate adapter accepts
raw JSON or a single entire lowercase json-labelled Markdown fence.
It does not search arbitrary prose for objects, repair truncated JSON,
coerce numbers, or relax the existing validator. The original validator
still checks schema, source anchors and reports delivered coverage.
Fourteen RED/GREEN tests include rejected malformed/multiple/prose-wrapped
payloads, duplicate fields, false anchors and incorrect types.
Original strict acceptance 1/4; candidate parse/anchor acceptance 4/4;
all four remain PARTIAL because of unresolved questions. The raw finals
and original results remain unchanged. No new model requests, zero new
provider cost. No runtime/parser integration or production promotion.
This is retrospective calibration to the exact observed framing issue,
not independent evidence of general robustness or review correctness.
