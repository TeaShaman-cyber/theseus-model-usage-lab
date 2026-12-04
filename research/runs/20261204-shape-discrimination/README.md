# Producer-shape discrimination calibration (#30)

Two authored synthetic counterfactual families, not new historical PRs.
In each, the exact consumer and contract are unchanged while producer
literal cardinality changes. Mean uses four vs five configured channels;
columns uses three vs four configured fields. Three independent reference
comparisons per variant establish the target behavior on fixed inputs.
The matching variants are negative controls for the specific target defect.

The existing exact AST function excerpt (I) is byte-identical across the
opposite variants in each family: the omitted declaration is on the same
line. The existing shape-hint extractor (J) appends the differing count,
without values, expected findings, witness outputs or case labels. Thus
I lacks evidence to discriminate the variants, while J preserves the
relevant cardinality. This is a deterministic representation test, not a
claim about model quality or all Python binding behavior.

Six unique no-tool packets are frozen before inference. I is evaluated
once per family as an underdetermined input, not counted as two distinct
cases. J is evaluated on each counterfactual separately. Conditional
concerns may be appropriate on I; a definitive finding or definitive clean
claim without sufficient evidence is unsupported. Judge strict schema,
source anchors, scope, known target detection and valid negative-control
abstention separately. Keep every observed attempt and its usage, including
schema-invalid outcomes; no retries or paid fallback. Stop on missing or
incomplete transport; further slots are separately admitted. Same Super
High generation settings and network deadlines as the prior control.

Reproduce offline:
    python3 -B -m unittest -v test_corpus
    python3 -B corpus.py | cmp - manifest.json

prepare.py builds the frozen schedule and probes without dispatching.
The manifest is evaluator-only; only plan.request.wire goes to the model.
No external source execution, production modifications or model training.
