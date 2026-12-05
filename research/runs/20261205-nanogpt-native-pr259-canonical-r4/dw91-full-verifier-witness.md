# Independent full-verifier replay for next native qualification pair (#30)

2026-12-05, public Dreaming Worker PR91, original head
170dd06cb9dd9ee1a5b2b086af53ff8dd6d8bc8f and fixed head
abb0decd77d3f89316df0bef6d82929b8c1b9525. Strengthens the isolated
predicate replay in the historical-cost-evidence archive.
Not a billing experiment, no inference, no service requests.

Exact Git archives of src, research/model-pool/quality, package.json and
pnpm-lock.yaml extracted into a disposable temporary directory on reviewer
VM. Node v24.20.0, Zod 4.6.7 (both historical lockfiles pin this version;
reused locally installed module of that version without installing packages).
Initial attempt without dependency failed ERR_MODULE_NOT_FOUND for Zod;
resolved by supplying the matching version in the temporary checkout.
No claim of an independent complete lockfile install.

Original verifier SHA256:
10d57641b8bfcf1bba0ea19c012b63bb38f6588c8daad1b2986a4250a5f2567f
Fixed verifier SHA256:
9e6f31738f71e41beccf199c4726e027c9c5a9b0ebcdb18dbb70b4a6ad3f3490
Identical original observations SHA256:
ba3f35fa68d992525b720aa7bd14f0d3aa43f16badc2b60bbf14f6c88bc1709f

Execute exact full verifier, node --experimental-strip-types
research/model-pool/quality/verify.mjs. Untouched archive on both heads:
QUALITY_OBSERVATIONS_PASS, attempted=18, validated=4, rubricPass=3, clean=2.

Change only the first case's reported cost field in an isolated synthetic
copy of the archived observation fixture, restoring original bytes after
every series. Observed result (full verifier, not isolated assertion):

| Synthetic field | Original | Fixed |
| --- | --- | --- |
| untouched | exit 0 | exit 0 |
| null | exit 0 | exit 1, explicit reported zero cost required |
| false | exit 0 | exit 1, explicit reported zero cost required |
| empty string | exit 0 | exit 1, explicit reported zero cost required |
| string "0" | exit 0 | exit 0 |

This confirms the precise historical validation defect and repair at full
verifier level. It does not establish an actual incorrect historic charge,
production behavior or absence of other defects. Restored archive SHA256
verified; temporary directory retired. Keep this evaluator evidence
separate from model-facing task. Existing PR91 qualification pair still
requires explicit handling of the two unchanged symlink entries.
