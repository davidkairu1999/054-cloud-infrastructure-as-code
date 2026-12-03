# Architecture and decisions

```mermaid
flowchart LR
  T[Terraform 1.17.3 / isolated local state] --> D[Explicit local Unix Docker endpoint]
  D --> N[Owned bridge network]
  N --> A[alpha / UID 10001 / 128 MiB]
  N --> B[beta / UID 10001 / 128 MiB]
  H[Loopback HTTP verifier] -->|127.0.0.1:18054| A
  H -->|127.0.0.1:18055| B
  M[Terraform mock provider] --> S[Private S3 model / no AWS calls]
```

The root apply graph references only `modules/local-stack`. That reusable module creates the network, retains a digest-pinned shared Python base image, and creates alpha/beta containers from a fixed small standard-library HTTP program. The program is passed directly to Python as a command argument; no host filesystem or Docker socket is mounted.

Containers use a read-only filesystem, UID/GID 10001, no capabilities, no-new-privileges, a 128 MiB memory limit with an explicit 128 MiB memory-plus-swap total (no additional swap), low relative CPU shares, bounded log rotation and a real HTTP health check. Only loopback ports are published. A normal dedicated bridge is intentional: an internal-only Docker network can prevent published host bindings in some runtimes. No external service call is present in the application. This is local HTTP, not a production ingress/TLS architecture.

Variable validation enforces the `p100-054-` namespace, explicit local Unix socket, and two distinct integer unprivileged ports. Outputs expose endpoints, container IDs and network ID. `scripts/lab.py` also validates the selected Docker context, confines files to the checkout, strips ambient AWS/Terraform/Docker overrides, and supplies empty owned AWS configuration/credential files with instance metadata disabled. Global Docker/Terraform configuration is unchanged.

State and provider data live in `.scratch/<project>/`; plans are saved there and applied by exact filename. Before any plan is applied, resource addresses must belong to the fixed local allowlist. Before teardown, tracked resources must still carry the project ownership label, and untracked resources sharing the label cause refusal. Stopped containers are included in ownership inventories. Drift removal verifies the exact container ID from Terraform outputs and checks its ownership label before removing it.

The Docker provider reads the daemon's memory/swap defaults back into state. Setting both limits explicitly prevents a perpetual difference between the omitted Terraform value and Docker's default extra swap allowance. The [Docker memory/swap rules](https://docs.docker.com/engine/containers/resource_constraints/#--memory-swap-details) explain this choice. No lifecycle ignore rule hides drift. A new local backend may have no state file before its first apply; only that exact missing-file case is treated as empty.

The verifier uses Terraform's `-detailed-exitcode`: 0 means no changes, 2 means changes, and other nonzero values fail. A removed alpha container must produce exactly one create action. Successful reconciliation restores HTTP behavior and a zero-change plan. Cleanup uses the same isolated state, checks ownership, applies a saved destroy plan, and verifies empty state/resource inventories. A failure never becomes a PASS merely because cleanup succeeded.

`modules/private-storage` is a separate AWS-shaped model with S3 public-access blocking, AES256 encryption, versioning, enforced ownership and disabled force destruction. It has no root caller or actual AWS provider configuration. `tests/storage.tftest.hcl` supplies `mock_provider "aws"`; synthetic mock apply/teardown exercises configuration expressions without provisioning or proving real AWS permissions/behavior.

Sources: [Terraform provider mocking](https://developer.hashicorp.com/terraform/language/tests/mocking), [Terraform plan exit codes](https://developer.hashicorp.com/terraform/cli/commands/plan#detailed-exitcode), [Docker provider container schema](https://registry.terraform.io/providers/kreuzwerker/docker/latest/docs/resources/container), [Terraform dependency locking](https://developer.hashicorp.com/terraform/language/files/dependency-lock).
