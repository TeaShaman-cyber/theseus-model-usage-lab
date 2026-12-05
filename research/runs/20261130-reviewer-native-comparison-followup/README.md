# Native comparison: tool-policy follow-up

Issue #30. Two paid sessions at 25254af7e8905fd627fcb62f52a02fe1b123c385.
Both returned HTTP 200 and a terminal tool_calls response, but neither tool
proposal was executed: file path rejected, SQL two-tool batch rejected.
File: 640 input, 57 output, 512 cached, estimated USD 0.00003080728.
SQL: 698 input, 60 output, estimated USD 0.000086044.
Both traces read back independently in Tempo and Langfuse; both completion
and tool integrity false. No automatic retries. No quality comparison.

At 4d3e6bcc2194539acf7a74b32a12daf9fa3a93c6, bounded fixture aliases
(relative, ./ and exact trusted absolute path) and at most two validated
tool calls per turn are supported. Other paths, duplicate tool identities
and larger batches rejected. No new tool or data permission. Exact rejected
file argument was not retained, so its specific spelling remains unknown.
RED/GREEN tests, 56 unit tests on both VMs, actual native keyless file
and SQL smoke completed (2/3 model requests, 1/3 tools). SQL mock includes
two independent proposals in one response. Fixture hashes unchanged.
Mock usage not actual model cost. Live post-fix verification remains pending.
Graph extension not introduced. No new paid calls after the two failures.
SHA256SUMS covers receipts and Langfuse readback.
