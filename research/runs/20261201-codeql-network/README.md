# CodeQL network census — first independently verified receipt

Research #30; Brain CLI #37 method transfer. CodeQL 2.27.6 bundle pinned by
SHA-256 in the workflow; hosted job completed successfully.
Run: https://github.com/TeaShaman-cyber/theseus-model-usage-lab/actions/runs/46710054222
Baseline 913ae5c6d0c4cc15f069a4fcf89004c9750e55ab; candidate
3292ad29e992c444bc2c2f64cafb4bac087e66f0.
Downloaded artifact checksums 10/10; independent exact source SHA-256 checks
3/3, and local AST comparison 16/16 coordinates across three arms.

Before: request, getresponse, monotonic, direct connection.close.
After: request, getresponse, monotonic, two close callback registrations.
Fixture: seven selected coordinates, excluding a mere attribute reference
and a callback registering readline rather than close.

The census observes member syntax, not dynamic receiver identity or a
proof of lifetime safety. Actual loopback regression tests in the candidate
exercise response detachment and recorder fault; 114/114 harness tests on
both VMs and 8/8 native recorded-stream replay scenarios on reviewer VM.
These runtime results are separate from CodeQL static evidence.
No paid inference, alert upload, deadline/retry policy changes or promotion
of the draft PR. Historical manifests refer to their original source pins.
