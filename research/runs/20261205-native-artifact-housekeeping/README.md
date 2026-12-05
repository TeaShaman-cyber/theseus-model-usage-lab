# Native reviewer evidence compaction (#30)

Eight historical native reviews, including the incomplete PR352 review,
verified against exact remote aggregate receipts and local stream hashes.
Each directory has a lossless compressed archive and a per-file manifest
on theseus-reviewer-lab under ~/.local/share/theseus-reviewer-archive.
The index records both digests. No raw model responses or credentials
are transferred to Git. This is local compaction, not remote backup.
Retain pending independent recovery and retention disposition.
To restore, verify both archive and manifest digests, extract in a new
private directory and verify every file against the manifest before
restoring the original path. Never redispatch consumed attempts.
