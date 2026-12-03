#!/usr/bin/env python3
"""Scoped local Terraform laboratory; no real AWS provider configuration exists."""

import argparse
import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {
    'module.lab.docker_container.app["alpha"]',
    'module.lab.docker_container.app["beta"]',
    "module.lab.docker_image.python",
    "module.lab.docker_network.lab",
}


def owned(path):
    path = Path(os.path.abspath(path))
    if path == ROOT or not path.is_relative_to(ROOT):
        raise ValueError("path must remain under this checkout")
    for parent in [path, *path.parents]:
        if parent == ROOT.parent:
            break
        if parent.is_symlink():
            raise ValueError("symlink paths are forbidden")
    return path


def project_name(value):
    if not re.fullmatch(r"p100-054-[a-z0-9-]{1,32}", value):
        raise ValueError("invalid owned project prefix")
    return value


def safe_environment(directory):
    directory = owned(directory)
    directory.mkdir(parents=True, exist_ok=True)
    files = {}
    for name in ["aws-config", "aws-credentials", "terraform.rc"]:
        path = owned(directory / name)
        if path.exists() and path.read_bytes():
            raise ValueError("expected empty isolated configuration file")
        if not path.exists():
            with path.open("x"):
                pass
            path.chmod(0o600)
        files[name] = str(path)
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("AWS_", "TF_", "DOCKER_"))
    }
    env.update(
        AWS_CONFIG_FILE=files["aws-config"],
        AWS_SHARED_CREDENTIALS_FILE=files["aws-credentials"],
        AWS_EC2_METADATA_DISABLED="true",
        TF_CLI_CONFIG_FILE=files["terraform.rc"],
        TF_DATA_DIR=str(directory / "terraform-data"),
        TF_IN_AUTOMATION="1",
        TF_INPUT="0",
        CHECKPOINT_DISABLE="1",
    )
    return env


class Lab:
    def __init__(self, name):
        self.name = project_name(name)
        self.directory = owned(ROOT / ".scratch" / self.name)
        self.env = safe_environment(self.directory)
        self.env["TF_VAR_project_name"] = self.name
        self.binary = owned(ROOT / ".tools" / "terraform")
        self.context = os.environ.get("P100_DOCKER_CONTEXT", "default")
        self.endpoint = None

    def terraform(self, *args, allowed=(0,), timeout=180):
        result = subprocess.run(
            [str(self.binary), *args],
            cwd=ROOT,
            env=self.env,
            text=True,
            capture_output=True,
            timeout=timeout,
        )
        if result.returncode not in allowed:
            # These commands contain only public configuration and synthetic labels.
            # Raw plans/state remain ignored; only error diagnostics are surfaced.
            raise RuntimeError(
                f"terraform {args[0]} failed ({result.returncode}): {result.stderr[-3000:]}"
            )
        return result

    def init(self):
        version = json.loads(self.terraform("version", "-json").stdout)["terraform_version"]
        if version != "1.17.3":
            raise RuntimeError("pinned Terraform 1.17.3 is required")
        self.terraform(
            "init",
            "-input=false",
            "-lockfile=readonly",
            f"-backend-config=path={self.directory / 'terraform.tfstate'}",
            timeout=300,
        )

    def check(self):
        self.terraform("fmt", "-check", "-recursive")
        self.init()
        validation = json.loads(self.terraform("validate", "-json").stdout)
        assert validation["valid"] and validation["error_count"] == 0
        tests = self.terraform("test", "-no-color", timeout=180).stdout
        print(tests)
        return {"validate": "PASS", "mock_tests": tests.strip().splitlines()[-1]}

    def docker(self, *args):
        return subprocess.run(
            ["docker", "--context", self.context, *args],
            cwd=ROOT,
            env=self.env,
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        ).stdout.strip()

    def local_docker(self):
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", self.context):
            raise ValueError("invalid explicit Docker context")
        endpoint = self.docker(
            "context", "inspect", self.context, "--format", "{{.Endpoints.docker.Host}}"
        )
        if not endpoint.startswith("unix:///"):
            raise ValueError("only local Unix-socket Docker contexts are permitted")
        self.endpoint = endpoint
        self.env["TF_VAR_docker_host"] = endpoint

    def inventory(self):
        return {
            "containers": self.docker(
                "container",
                "ls",
                "--all",
                "--no-trunc",
                "-q",
                "--filter",
                f"label=org.project100.project={self.name}",
            ).split(),
            "networks": self.docker(
                "network",
                "ls",
                "--no-trunc",
                "-q",
                "--filter",
                f"label=org.project100.project={self.name}",
            ).split(),
        }

    def state_addresses(self):
        result = self.terraform("state", "list", allowed=(0, 1))
        if result.returncode:
            state_file = owned(self.directory / "terraform.tfstate")
            if not state_file.exists() and "No state file was found!" in result.stderr:
                return []  # A newly initialized local backend has no state until apply.
            raise RuntimeError("unable to read isolated Terraform state")
        addresses = result.stdout.splitlines()
        if not set(addresses).issubset(ALLOWED):
            raise RuntimeError("state contains resources outside the permitted Docker lab")
        return addresses

    def plan(self, filename, destroy=False):
        plan = owned(self.directory / filename)
        args = [
            "plan",
            "-input=false",
            "-no-color",
            "-lock-timeout=15s",
            "-detailed-exitcode",
            f"-out={plan}",
        ]
        if destroy:
            args.append("-destroy")
        result = self.terraform(*args, allowed=(0, 2), timeout=180)
        data = json.loads(self.terraform("show", "-json", str(plan)).stdout)
        changes = []
        diagnostics = []
        for resource in data.get("resource_changes", []):
            if resource["address"] not in ALLOWED:
                raise RuntimeError("plan includes unapproved infrastructure")
            if resource["change"]["actions"] != ["no-op"]:
                changes.append(
                    {"address": resource["address"], "actions": resource["change"]["actions"]}
                )
                before = resource["change"].get("before") or {}
                after = resource["change"].get("after") or {}
                diagnostics.append(
                    {
                        "address": resource["address"],
                        "changed_attribute_names": sorted(
                            key
                            for key in set(before) | set(after)
                            if before.get(key) != after.get(key)
                        ),
                    }
                )
        self.plan_diagnostics = diagnostics  # Attribute names only; no state/plan values.
        return plan, result.returncode, changes

    def apply(self, plan):
        self.terraform(
            "apply", "-input=false", "-no-color", "-lock-timeout=15s", str(owned(plan)), timeout=300
        )

    def outputs(self):
        return {
            key: item["value"]
            for key, item in json.loads(self.terraform("output", "-json").stdout).items()
        }

    def http(self):
        results = {}
        for name, endpoint in self.outputs()["endpoints"].items():
            if not re.fullmatch(r"http://127\.0\.0\.1:[0-9]+", endpoint):
                raise RuntimeError("nonlocal output endpoint refused")
            deadline = time.monotonic() + 60
            while True:
                try:
                    with urllib.request.urlopen(endpoint + "/health", timeout=3) as reply:
                        response = json.loads(reply.read(4096))
                        assert reply.status == 200
                        assert response == {"service": name, "version": "1.0.0", "status": "ok"}
                    results[name] = response
                    break
                except (OSError, AssertionError):
                    if time.monotonic() >= deadline:
                        raise RuntimeError("HTTP readiness deadline exceeded") from None
                    time.sleep(0.5)
        return results

    def remove_owned_alpha(self):
        container_id = self.outputs()["container_ids"]["alpha"]
        if not re.fullmatch(r"[a-f0-9]{64}", container_id):
            raise RuntimeError("invalid owned container id")
        label = self.docker(
            "inspect", "--format", '{{index .Config.Labels "org.project100.project"}}', container_id
        )
        if label != self.name:
            raise RuntimeError("container label mismatch; refusing drift mutation")
        self.docker("container", "rm", "--force", container_id)
        return "removed only the Terraform-tracked, label-verified alpha container"

    def container_status(self):
        result = {}
        for name, container_id in self.outputs()["container_ids"].items():
            health = self.docker("inspect", "--format", "{{.State.Health.Status}}", container_id)
            user = self.docker("inspect", "--format", "{{.Config.User}}", container_id)
            bindings = json.loads(
                self.docker("inspect", "--format", "{{json .NetworkSettings.Ports}}", container_id)
            )
            assert health == "healthy" and user == "10001:10001"
            assert bindings["8000/tcp"] and all(
                binding["HostIp"] == "127.0.0.1" for binding in bindings["8000/tcp"]
            )
            result[name] = {"health": health, "user": user, "port_bindings": bindings}
        return result

    def destroy(self):
        self.state_addresses()
        self.assert_owned_resources()
        plan, _, changes = self.plan("destroy.tfplan", destroy=True)
        self.apply(plan)
        remaining = self.inventory()
        assert not self.state_addresses() and not any(remaining.values())
        return {"destroy_changes": changes, "remaining": remaining, "state_resources": 0}

    def assert_owned_resources(self):
        state = json.loads(self.terraform("show", "-json").stdout)
        inventory = self.inventory()
        tracked = {"containers": set(), "networks": set()}

        def visit(module):
            for resource in module.get("resources", []):
                if resource["address"] not in ALLOWED:
                    raise RuntimeError("state includes unrelated resources")
                if resource["type"] in {"docker_container", "docker_network"}:
                    kind = "container" if resource["type"] == "docker_container" else "network"
                    resource_id = resource["values"]["id"]
                    tracked[kind + "s"].add(resource_id)
                    args = [kind, "ls", "--no-trunc", "-q", "--filter", f"id={resource_id}"]
                    if kind == "container":
                        args.append("--all")
                    exists = self.docker(*args)
                    if exists and resource_id not in inventory[kind + "s"]:
                        raise RuntimeError("tracked resource no longer has the ownership label")
            for child in module.get("child_modules", []):
                visit(child)

        visit(state.get("values", {}).get("root_module", {}))
        if any(set(inventory[kind]) - tracked[kind] for kind in tracked):
            raise RuntimeError(
                "untracked resources share the project label; inspect before mutation"
            )


def verify_runtime(lab):
    evidence = owned(ROOT / "evidence")
    evidence.mkdir(exist_ok=True)
    report = {"status": "FAIL", "runtime": "real local Docker via Terraform", "steps": []}
    owns_stack = False

    def record(step, result):
        item = {"step": step, "result": result}
        report["steps"].append(item)
        print(json.dumps(item, sort_keys=True), flush=True)

    try:
        lab.local_docker()
        if any(lab.inventory().values()):
            raise RuntimeError("verification requires an unused owned project name")
        record("configuration and mocked tests", lab.check())
        if lab.state_addresses():
            raise RuntimeError("verification requires empty isolated state")
        plan, code, changes = lab.plan("create.tfplan")
        assert code == 2 and len(changes) == 4
        record("initial plan", changes)
        owns_stack = True
        lab.apply(plan)
        record("actual container health and loopback bindings", lab.container_status())
        record("applied HTTP verification", lab.http())
        _, code, changes = lab.plan("unchanged.tfplan")
        record(
            "subsequent plan inspection",
            {"detailed_exitcode": code, "changes": changes, "attributes": lab.plan_diagnostics},
        )
        assert code == 0 and not changes
        record("zero-change plan", {"detailed_exitcode": code, "changes": changes})
        record("controlled owned drift", lab.remove_owned_alpha())
        plan, code, changes = lab.plan("reconcile.tfplan")
        assert code == 2 and changes == [
            {"address": 'module.lab.docker_container.app["alpha"]', "actions": ["create"]}
        ]
        record("drift detected", changes)
        lab.apply(plan)
        record("reconciled HTTP verification", lab.http())
        _, code, changes = lab.plan("reconciled-clean.tfplan")
        assert code == 0 and not changes
        record("reconciled zero-change plan", {"detailed_exitcode": code})
        report["functional_checks"] = "PASS"
    finally:
        try:
            if owns_stack:
                record("scoped destruction and cleanup", lab.destroy())
                if report.get("functional_checks") == "PASS":
                    report["status"] = "PASS"
        finally:
            owned(evidence / "runtime.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["check", "start", "verify", "destroy"])
    args = parser.parse_args()
    lab = Lab(os.environ.get("P100_PROJECT", "p100-054-local"))
    if args.command == "check":
        print(json.dumps(lab.check(), sort_keys=True))
    elif args.command == "verify":
        verify_runtime(lab)
    elif args.command == "start":
        lab.local_docker()
        lab.init()
        lab.state_addresses()
        lab.assert_owned_resources()
        plan, _, changes = lab.plan("start.tfplan")
        print(json.dumps({"planned_changes": changes}, sort_keys=True))
        lab.apply(plan)
        print(
            json.dumps(
                {"http": lab.http(), "endpoints": lab.outputs()["endpoints"]}, sort_keys=True
            )
        )
    else:
        lab.local_docker()
        lab.init()
        print(json.dumps(lab.destroy(), sort_keys=True))
