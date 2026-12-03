# Verification record

The authoring host is an 8 GB Apple Silicon Mac with Python 3.12.2 and no Docker Engine. Terraform is installed locally inside the repository from the official 1.17.3 archive after comparing both official and pinned SHA-256 checksums. Provider locking explicitly includes Darwin arm64 and Linux amd64.

Local results below distinguish configuration validation, mocked provider execution and Python guard tests. None of those is reported as a running infrastructure deployment. Real Docker provisioning and HTTP/drift/teardown evidence must come from the isolated Linux CI job before the project is classified Implemented.

## CI operational evidence

The verifier records sanitized step summaries in `runtime.json` and `runtime-demo.txt`. It checks actual container health/user/port bindings, HTTP JSON from both services, zero-change plans, removal of one positively identified owned resource, drift detection, reconciliation, HTTP recovery, destruction and empty inventories. It saves no state or binary plans in the uploaded evidence directory.

Trivy 0.77.0 scans the Terraform configuration and exact retained Python base image. Its installer verifies a pinned release-archive checksum; scan deadlines are bounded. Findings are informational evidence, not automatically suppressed. If the vulnerability database, scanner or network is unavailable, `scan-status.json` reports unavailability rather than zero findings. Until an actual scan completes, no scan result is claimed.

## Boundaries

- AWS tests use a mocked provider; there is no AWS deployment, credential use or cloud resource API call.
- The Python application has no third-party runtime dependency. The dependency audit covers development tooling.
- Python guard-test coverage excludes the real Docker runtime paths exercised in CI; report its measured percentage without inferring coverage from configuration checks.
- State, plans, provider binaries and local configuration remain ignored in `.scratch`/`.tools`.
- Successful teardown removes only owned containers/network; the shared digest-pinned base image is intentionally retained in the Docker cache. The CI runner itself is ephemeral.

## Executed local results — 2026-12-03

- Terraform 1.17.3 archive: official and pinned SHA-256 verified; no system installation.
- Initialization and provider locking: passed for Darwin arm64 and Linux amd64.
- Terraform formatting and schema validation: passed.
- Terraform mocked tests: **7 passed, 0 failed** (5 Docker configuration/input runs and 2 private-storage runs). These provisioned no actual Docker or AWS resources.
- Python guard tests: **15 passed**. Measured helper line coverage **46.15%** (108/234 statements); runtime-only branches remain for actual CI verification.
- Ruff lint/format, Python dependency consistency and diff checks: passed.
- Tooling dependency audit: **0 known vulnerabilities** among 33 pinned distributions.
- Real Docker lifecycle, actual HTTP, drift reconciliation and scans: **pending isolated Linux CI**; local Docker is absent.
