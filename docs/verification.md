# Verification record

[Successful isolated Linux run 47230507167](https://github.com/davidkairu1999/054-cloud-infrastructure-as-code/actions/runs/47230507167) exercised source [`fedb55a935c3ae6da45646bfe5d54c7fa05ad9e3`](https://github.com/davidkairu1999/054-cloud-infrastructure-as-code/commit/fedb55a935c3ae6da45646bfe5d54c7fa05ad9e3). Sanitized [machine-readable evidence](observed-evidence.json) and the [actual terminal transcript](demo.txt) retain that identity. The batch release checkpoint records the final documentation commit and its matching workflow separately.

| Check | Actual result |
| --- | --- |
| Terraform 1.17.3 download | Official/pinned archive checksums verified |
| Provider locking | Docker 4.7.0 and AWS 6.75.0, Darwin arm64 and Linux amd64 |
| Formatting, initialization, schema validation | Passed |
| Mocked Terraform module tests | 7 passed: 5 Docker configuration/input and 2 private-storage runs |
| Python guard tests | 17 passed, no failures/errors/skips |
| Measured Python helper statement coverage | 115/246, 46.75%; actual infrastructure checks run separately without coverage instrumentation |
| Ruff lint/format and locked installation | Passed |
| Tooling audit | 33 distributions, 0 known vulnerabilities |
| Initial actual plan/apply | Exactly 4 permitted resources; both containers healthy, UID 10001 and loopback ports verified |
| Actual HTTP | Both alpha and beta returned expected health/version JSON |
| Unchanged infrastructure plan | Detailed exit code 0, no changes |
| Controlled drift | Removed only the exact-ID/label-verified alpha container |
| Drift plan and reconciliation | Exit code 2, only alpha recreated; both HTTP services recovered |
| Reconciled infrastructure plan | Detailed exit code 0 |
| Scoped destruction | Empty state; zero owned containers/networks |

The authoring host is an 8 GB Apple Silicon Mac with no Docker. Terraform formatting/validation, all 7 mocked runs and Python tests also passed locally. Those checks are separate from the actual Docker lifecycle on the Ubuntu runner. No AWS APIs or real AWS deployment occurred.

## Reviewed scan results

Trivy 0.77.0 completed both scans. Terraform configuration produced 2 findings in the mocked private-storage module: HIGH customer-managed KMS encryption absent, and LOW bucket access logging absent. The model uses AES256 encryption and blocked public access; it is excluded from the apply graph. Customer-managed keys and logging infrastructure are outside this bounded local lab. These findings remain visible and are not described as a production-ready storage policy.

The exact upstream Python base image produced 238 vulnerability findings: 54 HIGH, 85 MEDIUM, 90 LOW and 9 UNKNOWN. Nine findings had fixed versions available, including HIGH `libzstd1` CVE-2026-124851 (fixed in `1.5.7+dfsg-1+deb13u1`), two other OS findings and six language-package findings. The module intentionally consumes the pinned upstream image directly; it does not build a patched distribution. These retained findings limit security claims even though functional infrastructure verification passes. Counts are package findings at scan time, not necessarily distinct CVEs, and no clean-image claim is made.

## Failures resolved and boundaries

Actual CI caught two issues that mocked configuration tests could not establish. A new local backend has no state file until its first apply; the harness now recognizes only that exact missing-file case and still rejects other state failures. Docker also fills an omitted swap allowance while the provider expects the unset Terraform value. Value-free plan diagnostics identified only `memory_swap`; explicit 128MiB memory plus 128MiB memory-and-swap total restored true zero-change plans without ignoring drift. See the [resource-limit decision](architecture.md).

State, binary plans, provider data and empty AWS configuration remain ignored scratch files and are never published. Summaries contain resource addresses/actions and changed attribute names, not state values. Cleanup intentionally retains the shared digest-pinned base image in Docker's cache; the ephemeral CI runner owns that cache. No global prune runs.

Limits: one local environment, no real AWS behavior/permissions verification, no distributed state locking, and no production reliability claim. The second-environment challenge remains unimplemented. Personal documentation review, walkthrough and independent practice remain pending.
