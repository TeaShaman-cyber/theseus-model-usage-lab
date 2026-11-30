# Advisory CRAP and Sonar evidence

Ported from Repo Search Lab #246/#272 at tree 67a536f573b897dbb8c7daf826413ac8c5586c34, with exact SHA and file-inventory checks retained.
The CRAP proxy uses measured branch opportunities (line fallback), not basis-path coverage; scores are diagnostic, not defects or approval. Scope: tracked active Python in src, scripts and research (excluding tests and research/runs receipts). Native offline unit suites in tests and research/* are measured together. The sandbox integration driver and actual model runs are separate; unexecuted active modules remain visible with zero coverage, not silently excluded. Exact source inventory is verified before CRAP and Sonar.

Coverage is measured once and reused in Sonar. Automatic Sonar analysis already exists; the OIDC scan is conditional on SONAR_CI_ENABLED=true, same-repository PRs only. Do not enable until automatic-analysis state and OIDC binding are verified. No required status or merge authority changes.

Local: Python 3.11, clean commit, install hashed requirements.lock with --require-hashes, use clean crapper at fdd0c01387e4211c74b23c2cdd11c06d90883838; CRAPPER_SOURCE=/path/to/crapper sh qa/crap/run.sh /fresh/output.
