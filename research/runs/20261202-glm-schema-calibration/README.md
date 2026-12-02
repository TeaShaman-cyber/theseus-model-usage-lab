# GLM 5.3 Flash numerical schema calibration (#34)

Bounded substitute for Kimi K3.1 Pro, whose NVIDIA Build page says programmatic access is not available yet. No attempt to access Kimi programmatically. GLM is listed in the attached NIM catalog, and NVIDIA documents a free prototype endpoint with a programmatic example:
https://build.nvidia.com/z-ai/glm-5-3-flash/build
https://build.nvidia.com/z-ai/glm-5-3-flash/apireference

Twelve fixed attempts: six numerical cases and the same original/typed prompts as the previous CPU/NIM series, one sample per cell, counterbalanced order. No tools, no arbitrary source, no undocumented JSON response format or reasoning parameters. Temperature .5, top_p 1 and seed 0 as documented defaults; cap 16384 chosen for bounded numerical reasoning; SSE. This is a different complete serving profile, not a pure model-weight comparison with Nemotron. The strict acceptance gate and independent numerical oracles are unchanged. No use of third-party production code.

Sequential admission, no retry. Stop on non-200, transport failure or positive reported cost. Missing token accounting or billing data remains unknown; free trial documentation does not establish actual account debit. Raw SSE is private, only validated aggregate evidence will be retained in the research ledger. Frozen manifest SHA-256 cc2ccdc59ce9b2eae7347da608b531bdaf40564b8c302b5f1cefa457c7ecd802. Existing custody implementation reused; independent replay and loopback tests cover the twelve exact requests. No GitHub Actions dependency.
