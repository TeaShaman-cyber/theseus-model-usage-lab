Exact public Apache-2.0 Theseus Dreaming Worker source, PR #138.
Path research/openrca/verify_trace.py.
a.txt: 0958a0429c54415173c59344ba7c8eb26d0eff52.
b.txt: b07af6bf84789b3124d141976822b3e39ac6c729.
Original comment 4733683528. PR remains open at time of collection.
Source provenance: https://github.com/TeaShaman-cyber/theseus-dreaming-worker/pull/138
Hashes pinned in packet.py. Witness in test_packet.py executes the exact
aggregate and validate_curve functions against synthetic one-day, 51-row
receipts; constants and digest helper stubbed. Both numeric controls pass;
Boolean values accepted by a and rejected by b. Not a real receipt replay.
Source-only packet does not contain comment, fix, witness or case label.
