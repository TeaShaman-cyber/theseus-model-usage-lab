# Completed historical baseline-acceptance invariant contrast

All eight frozen slots completed HTTP 200 / DONE / stop with valid JSON.
The original version accepts a report with a failed required baseline;
the repaired version rejects it. The bounded independent historical
receipt replay is unchanged and reproduced. All eight correctly classify
the specified target; no false positives on the repaired control.

| Model | Baseline tokens | Rule tokens | Baseline seconds | Rule seconds |
|---|---:|---:|---:|---:|
| Super | 13724 | 19053 | 40.670 | 85.920 |
| Lightning | 29116 | 28214 | 142.074 | 258.653 |

Super describes both defective acceptance paths with and without the
rule; Lightning describes the run path only in both arms. Super rule
separates the two paths into two findings; this is not extra target
detection. Lightning baseline's line 126 is the beginning of the return
expression, but the cited baseline call is actually line 128. Rule arm
anchors the call correctly. All four positive answers have correct target
semantics; three have exact cited anchors. No QA evidence was supplied,
and all findings correctly set qa_known=false.

The rule increases Super total tokens by 38.8%; Lightning total tokens
decrease 3.1%, while summed request durations increase for both models.
One observation per condition, selected historical case, common
retrospective contract given explicitly, and cross-day completion of
two slots. These descriptive contrasts do not isolate causality or
generalize to blind review. The previous checkpoint is retained as
historical evidence, not overwritten. No DeepSeek or new infrastructure.
The next useful question is independent discovery of a relevant existing
requirement, without providing the target contract in the prompt.
