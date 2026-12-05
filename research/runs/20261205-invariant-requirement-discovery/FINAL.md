# Completed ordinary-documentation invariant contrast (#34)

Eight frozen NIM requests completed (HTTP 200, DONE, stop, strict JSON).
The supplied README and producer script were identical in both historical
versions. Only the report implementation changed; the 57 tracked Python
paths were identical. The target contract was not stated in the prompt.
Independent execution of the exact source path predicate selects 35/57
paths in the original and 57/57 in the corrected version. The 22 omitted
paths are listed in report.json; this counts file selection, not measured
coverage points or function units. Existing pinned native test evidence
independently rejects the original with the later regression test.

| Model | Baseline target detected | Rule target detected | Baseline refuted findings | Rule refuted findings |
|---|---:|---:|---:|---:|
| Super | no | no | 1 | 1 |
| Lightning | yes | yes | 1 | 0 |

Super misses the scope defect in both arms. With the rule on the original,
and without it on the repaired version, it incorrectly assumes FileCoverage
is not itself the line mapping; the original line-fallback test, passing in
the archived pinned replay, directly refutes that claim. Lightning finds
the real scope defect in both arms. Its baseline also incorrectly treats
coverage.py patch=subprocess as invalid and labels both findings qa_known
without supplied QA evidence. The pinned coverage.py 7.13.5 configuration
reference documents patch as a list of patch names including subprocess:
https://coverage.readthedocs.io/en/7.13.5/config.html#run-patch .
Lightning rule correctly traces the report filter, with the minor caveat
that actual coverage data for each script was not supplied; omission occurs
even without coverage records. Target recognition, additional false
findings, QA attribution and structural schema are scored separately.
No detection gain; possible improvement in answer quality for Lightning,
not a replicated causal result.

Each attempt retains its original frozen request, admission, dispatch,
result, process exit and lossless raw SSE capture through DONE. All exact
request, source, response and final-answer hashes checked; all eight
captures scanned for credential patterns before Git persistence, no matches.
No separate archive or Drive copy; the gzip files are canonical Git
artifacts, not transient runtime output. No DeepSeek calls or production
reviewer configuration changes.
