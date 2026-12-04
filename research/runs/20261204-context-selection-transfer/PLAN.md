# Prospective transfer check (#30)

Three fixed function seeds on historical merged PR revisions:
Session Search #190 compare_topk; Dreaming Worker #138 compact.pack;
Dreaming Worker #153 record_task_outcome. Cases chosen from PR metadata
and function names before evaluation, not independently blinded.
No reviewer comments used. Existing study feature extractors reused.

Source directory immediate Python, shell and Markdown files plus tests/
for Session Search (recursive). Other paths explicitly omitted.
Read exact Git objects, parse source, never execute candidate code.
Baseline top2 exact symbol references. Composite union of top2 positive
matches in each of four channels (symbol, filename, literal field
overlap including candidate constructors, shared non-stdlib from-import).
Ties path ascending. Maximum eight files, duplicates removed.
Same rule for all cases; no per-case tuning. No LLM or network inference.

Evaluate known relevant test-file recovery by inspecting actual tests
after collection, not by using expected paths as inputs to selector.
Known tests are partial relevance labels, not exhaustive ground truth.
Report counts, bytes, misses and irrelevant/uncertain selected evidence.
This is a transfer check of syntactic retrieval, not model accuracy,
not a repository-wide search or a claim of dependency resolution.
