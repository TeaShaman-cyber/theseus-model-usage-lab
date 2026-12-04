# Independent follow-up verification, 2026-12-04

Research #30; supplements the original immutable observation records.
Existing Grafana MCP and DeepInfra account proxy were sufficient for these
read-only checks. No new inference, production mutation or infrastructure.

## TraceQL

Re-executed the exact original combined query from #411 panel 5 against
the existing grafanacloud-traces datasource, range
2026-12-02T13:20:00Z to 2026-12-02T13:40:00Z:

```text
{resource.service.name="session-search-router" && resource.deployment.environment.name="issue137-candidate" && name="session_search.mcp"} | quantile_over_time(duration, .5, .95)
```

Successful response: two series labelled p=0.5 and p=0.95, each with
241 samples and six positive samples. This is a retrospective query of
historical trace data on the currently available backend, not a record
of the original December 2 execution. Confirms combined-query support
in the actual accessible backend, not merely in vendor documentation.
Do not score the absent historical syntax finding as a miss.

## Billing reconciliation

Recomputed totals from the four completed native sessions (PR497,
PR259 original, PR259 corrected, PR411), using captured usage per turn.
DeepInfra GET /payment/usage?from=current returned HTTP 200.
Exactly one December billing group for DeepSeek-V4.1-Flash-1017 matched
all three usage totals: 255512 uncached input tokens, 4140800 cached
tokens, 127798 output tokens. Group billed cost 8 cents; sum of
session estimates USD 0.07478674. This establishes aggregate billing
reconciliation, not separate exact charges for each session.
The documented request-cost lookup returned HTTP 404 through the
configured proxy; per-request ledger reconciliation was not established.
Account balance and unrelated billing records intentionally excluded.

The previous unknown actual aggregate cost is superseded by this
readback, and the original historical execution status remains distinct
from the successful retrospective query.
