# Project 054 — Cloud Infrastructure as Code

**Status: Implemented; actual isolated Linux lifecycle and source-bound CI verified.** Personal learning remains pending.

The application is an infrastructure laboratory with a reusable Terraform module for a dedicated Docker network and two nonroot HTTP services. Inputs constrain project scope, local daemon access and loopback ports. A checksum-verified Terraform binary and committed platform-specific provider locks support reproducibility.

The actual-runtime driver creates an isolated plan, applies it, verifies both services, confirms a zero-change plan, removes one exact-ID/label-verified container, detects its drift, reconciles it and destroys owned resources. State/plan files remain private local artifacts. A separate private S3 model is exercised exclusively through a mocked AWS provider and is excluded from root deployment.

See [verification.md](verification.md) for measured checks and CI publication evidence, and [demo.txt](demo.txt) for sanitized demonstrations. Local Docker is absent, so local formatting/validation/mocked tests must not be described as real provisioning. No public-cloud deployment or expenditure is authorized or performed.

Known limits: one local environment, one Docker host, no production secret backend or state locking service, no multi-operator filesystem race defense, and no real AWS behavioral validation. Relative CPU shares do not provide a hard CPU quota. The shared base image remains cached after teardown; no global prune is used.

The second-environment challenge is reserved and unimplemented. Documentation review, personal code walkthrough and independently implemented practice remain pending; status must not become Completed.

Evidence-based résumé draft: “Built a reproducible Terraform lab that provisions two isolated local HTTP containers, proves zero-change plans, detects and reconciles controlled resource drift, and verifies scoped teardown, with mocked tests for a private AWS storage module.”

Observed evidence:17 Python guard tests passed with 46.75% measured helper statement coverage, plus 7 mocked Terraform runs. Real plan/apply, both healthy HTTP services, two zero-change plans, controlled alpha drift/reconciliation and empty state/container/network cleanup passed. The tooling audit found 0 known vulnerabilities among 33 distributions. Trivy reported 2 mocked AWS configuration findings and 238 upstream-image vulnerability findings (9 with fixes available); these limitations are detailed in verification.md and are not suppressed.
