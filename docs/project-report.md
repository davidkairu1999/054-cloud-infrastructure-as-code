# Project 054 — Cloud Infrastructure as Code

The application is an infrastructure laboratory with a reusable Terraform module for a dedicated Docker network and two nonroot HTTP services. Inputs constrain project scope, local daemon access and loopback ports. A checksum-verified Terraform binary and committed platform-specific provider locks support reproducibility.

The actual-runtime driver creates an isolated plan, applies it, verifies both services, confirms a zero-change plan, removes one exact-ID/label-verified container, detects its drift, reconciles it and destroys owned resources. State/plan files remain private local artifacts. A separate private S3 model is exercised exclusively through a mocked AWS provider and is excluded from root deployment.

See [verification.md](verification.md) for measured checks and CI publication evidence, and [demo.txt](demo.txt) for sanitized demonstrations. Local Docker is absent, so local formatting/validation/mocked tests must not be described as real provisioning. No public-cloud deployment or expenditure is authorized or performed.

Known limits: one local environment, one Docker host, no production secret backend or state locking service, no multi-operator filesystem race defense, and no real AWS behavioral validation. Relative CPU shares do not provide a hard CPU quota. The shared base image remains cached after teardown; no global prune is used.

The second-environment challenge is reserved and unimplemented. Documentation review, personal code walkthrough and independently implemented practice remain pending; status must not become Completed.

Draft résumé bullet, usable after actual CI runtime verification: “Built a reproducible Terraform lab that provisions two isolated local HTTP containers, proves zero-change plans, detects and reconciles controlled resource drift, and verifies scoped teardown, with mocked tests for a private AWS storage module.”
