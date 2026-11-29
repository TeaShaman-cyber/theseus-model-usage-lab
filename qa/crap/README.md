# Advisory CRAP and Sonar evidence

Ported from Repo Search Lab #246/#272 at tree 67a536f573b897dbb8c7daf826413ac8c5586c34, with exact SHA and file-inventory checks retained.
The CRAP proxy uses measured branch opportunities (line fallback), not basis-path coverage; scores are diagnostic, not defects or approval. Initial scope: tracked Python under src (new reviewer). Legacy research scripts have separate native unit tests; heavy model and sandbox integration executions are not included in coverage. Extend measurement scope only with explicit suite/source inventory verification. Sonar static analysis may still inspect research; coverage exclusions do not imply tested files.

Coverage is measured once and reused in Sonar. Automatic Sonar analysis already exists; the OIDC scan is conditional on SONAR_CI_ENABLED=true, same-repository PRs only. Do not enable until automatic-analysis state and OIDC binding are verified. No required status or merge authority changes.

Local: Python 3.11, clean commit, install pinned requirements, use clean crapper at fdd0c01387e4211c74b23c2cdd11c06d90883838; CRAPPER_SOURCE=/path/to/crapper sh qa/crap/run.sh /fresh/output.
