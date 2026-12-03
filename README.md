# Project 054 — Cloud Infrastructure as Code

A real Terraform laboratory that provisions **local Docker infrastructure**: one uniquely labeled bridge network and two small nonroot HTTP containers. The verification driver plans, applies, checks both services, proves a zero-change plan, removes one positively identified owned container, detects and reconciles that drift, then destroys only the owned resources.

A separate private AWS storage module is tested exclusively with Terraform's mocked provider. It is not part of the root apply graph and must never be applied to AWS for this project.

Verified on isolated Ubuntu CI: 17 Python tests, 7 mocked Terraform runs, real plan/apply and HTTP, zero-change plans, controlled drift/reconciliation and empty owned resource cleanup. Scan findings remain disclosed in [verification](docs/verification.md).

## Setup and verify

Prerequisites: Python 3.12 and a local Docker Engine/context. Docker is absent on the authoring Mac, so real infrastructure verification runs on an isolated Ubuntu 24.04 GitHub Actions runner. The pinned Python image supports Linux arm64 and amd64. No cloud account, credentials, paid resource, privileged app container or Docker socket mount is needed.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-dev.txt
.venv/bin/python scripts/install_terraform.py
.venv/bin/python scripts/lab.py check
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest
.venv/bin/pip-audit -r requirements-dev.txt
```

The installer downloads Terraform **1.17.3** only into `.tools/`, checks the official checksum list against a committed SHA-256 pin, then verifies the archive bytes. It changes no system or global configuration. `.terraform.lock.hcl` includes verified provider packages for `darwin_arm64` and `linux_amd64`: `kreuzwerker/docker 4.7.0` and `hashicorp/aws 6.75.0`. Normal initialization uses `-lockfile=readonly`.

## Start, inspect and stop

```sh
P100_PROJECT=p100-054-local .venv/bin/python scripts/lab.py start
curl --fail --max-time 3 http://127.0.0.1:18054/health
curl --fail --max-time 3 http://127.0.0.1:18055/health
P100_PROJECT=p100-054-local .venv/bin/python scripts/lab.py destroy
```

The scripts explicitly select Docker context `default`. Set `P100_DOCKER_CONTEXT=desktop-linux` if that names your local Docker Desktop context. Any non-Unix-socket endpoint is rejected; no ambient Docker context is changed. Run one infrastructure stack at a time.

For the complete disposable lifecycle, select a fresh unused project name:

```sh
P100_PROJECT=p100-054-check .venv/bin/python scripts/lab.py verify
```

The verifier requires empty isolated state and no colliding labeled resources. It performs real requests and final cleanup automatically. It records only sanitized summaries in `evidence/runtime.json`; binary plans, Terraform state, provider data and isolated configuration stay beneath ignored `.scratch/<project>/` and are never uploaded. The exact image is retained as a Docker cache because it may be shared; containers and the dedicated network must be absent after destruction. No global prune occurs.

## What is verified

- Terraform formatting, initialization, schema validation and mocked module assertions.
- Actual plan/apply with only four allowed resource addresses.
- Healthy UID 10001 application containers, explicit loopback bindings and real HTTP responses.
- An unchanged plan with detailed exit code 0.
- Exact-ID and label-checked removal of the owned alpha container.
- Drift plan with exit code 2 that recreates only alpha; successful reconciliation and HTTP recovery.
- Another unchanged plan, followed by scoped destruction, empty state resources and empty owned container/network inventories.

The [CI workflow](.github/workflows/verify.yml) also executes Python guard tests, a development-tooling audit and bounded Trivy configuration/base-image scans. Scan findings or unavailability are reported explicitly. Local validation and mocked tests do not prove a working Docker deployment; see the [actual verification record](docs/verification.md).

## Documentation and learning

- [Architecture and decisions](docs/architecture.md)
- [Verification evidence](docs/verification.md)
- [Sanitized demonstration](docs/demo.txt)
- [Learning guide](docs/learning-guide.md)
- [Project report](docs/project-report.md)

The AWS module models blocked public access, encryption, versioning and ownership controls; its tests use synthetic values without AWS APIs. Local Docker provisioning and mocked AWS checks are not cloud deployment.

Reserved independent challenge: add an independently isolated second environment and verify separate state and teardown — **unimplemented**. Personal documentation review, walkthrough and independent practice remain pending.
