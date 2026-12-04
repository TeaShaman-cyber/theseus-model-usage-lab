# Historical reviewer evidence compaction (#34)

Six stopped NIM experiments, 192 retained provider streams, verified against
capture hashes in the exact previously pushed research revision. Each original
directory is archived losslessly under the same VM's private
~/.local/share/theseus-reviewer-archive. The inventory includes per-file SHA256,
size and mode, directory modes, archive digest and exact Git receipt identity.
No raw provider data is committed. This local archive is not an independent
remote backup. Keep until the independent recovery and retention requirement
is discharged. Preserve incomplete attempts and their missing-terminal status.

Restore only if the target original directory is absent, using the exact
archive path and verified archive digest in inventory.json. Extract into a
new private temporary directory, verify all file/directory entries against
inventory.json, and restore the original tree under theseus-reviewer-live.
Do not rerun consumed dispatches. Existing experiment source and summary
archives remain immutable. No inference or change to runtime policy.
