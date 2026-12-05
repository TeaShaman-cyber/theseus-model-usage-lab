# CPU SSE replay fault matrix (#30)

Public synthetic tea-sentence fixture generated once per CPU run by pinned
Phi-4-mini Q4_K_M and llama.cpp b12849, no external inference API. Replay
same captured bytes over actual loopback HTTP through native DSH rc.5 and
buffered relay. Five arms per fixture: normal, delay per SSE line (60ms),
forced downstream socket shutdown, omitted DONE, truncated first JSON.
No raw private VM traces, prompts, credentials or paid requests included.

First source 1b771c68cfdcf7dd610cbba814322ebbc1ed15b7, run 46574943236,
artifact 15452452315, ZIP SHA256
6ea100db6705fc0b04bc4ffb5e4d3f85544b3c2408b05b71fe8ef2c2db499bc2.
5/5, 6026 bytes, 21 generated tokens, delayed span 2.766s. Sonar flagged
command-line output path injection; removed arbitrary output directory
argument, fixed names in workflow-selected cwd. No production transport
change. Second source a85677dbca2f64765b24bd81fd737a768ec31dc2,
run 46575153252, artifact 15452098750, ZIP SHA256
902d6c269bd4d490bfc1f46aa3bf6895b369bcdbd200ac5600c37c88d51ac3d0.
5/5, 3798 bytes, 12 generated tokens, delayed span 1.685s. All five CI
checks SUCCESS on second source. Both downloaded ZIP hashes and every
expected replay prefix SHA256/length/terminal disposition independently
checked. Normal and delayed native output exact; downstream disconnect
preserves complete final despite native exit1; incomplete streams preserve
received bytes only, no final custody or false completion. Four additional
synthetic loopback controls passed on reviewer VM, 100 unit tests both VMs
at first source and 100 on coordinator at corrected source. Two CPU model
calls total across both runs, 10 replay requests, no paid inference.
Short streams and scaled delays do not establish actual long-idle or
provider-specific timeout guarantees. Replay does not evaluate model quality.
