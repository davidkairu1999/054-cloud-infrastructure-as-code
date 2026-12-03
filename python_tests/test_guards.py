import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from scripts.lab import Lab, owned, project_name, safe_environment


@pytest.mark.parametrize(
    "name", ["unrelated", "p100-054-../other", "p100-054-", "p100-054-" + "a" * 33]
)
def test_project_scope(name):
    with pytest.raises(ValueError, match="prefix"):
        project_name(name)


def test_accepted_name():
    assert project_name("p100-054-ci-123") == "p100-054-ci-123"


def test_outside_path_rejected():
    with pytest.raises(ValueError, match="checkout"):
        owned("/tmp/unrelated-terraform-state")


def test_symlink_rejected(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real)
    with pytest.raises(ValueError, match="symlink"):
        owned(link / "state")


def test_ambient_credentials_and_config_removed(tmp_path, monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "synthetic-test-value")
    monkeypatch.setenv("AWS_PROFILE", "synthetic-test-profile")
    monkeypatch.setenv("TF_CLI_ARGS_apply", "-target=unrelated")
    monkeypatch.setenv("DOCKER_HOST", "ssh://remote.invalid")
    env = safe_environment(tmp_path / "isolated")
    assert "AWS_ACCESS_KEY_ID" not in env and "AWS_PROFILE" not in env
    assert "TF_CLI_ARGS_apply" not in env and "DOCKER_HOST" not in env
    assert env["AWS_EC2_METADATA_DISABLED"] == "true"
    assert open(env["AWS_SHARED_CREDENTIALS_FILE"]).read() == ""
    assert open(env["TF_CLI_CONFIG_FILE"]).read() == ""


def test_nonempty_config_preserved_and_rejected(tmp_path):
    directory = tmp_path / "isolated"
    directory.mkdir()
    config = directory / "aws-config"
    config.write_text("synthetic existing content")
    with pytest.raises(ValueError, match="empty"):
        safe_environment(directory)
    assert config.read_text() == "synthetic existing content"


def test_remote_context_refused(monkeypatch):
    lab = Lab("p100-054-test-remote")
    monkeypatch.setattr(lab, "docker", lambda *args: "tcp://remote.invalid:2375")
    with pytest.raises(ValueError, match="Unix"):
        lab.local_docker()


def test_state_scope_refused(monkeypatch):
    lab = Lab("p100-054-test-state")
    monkeypatch.setattr(
        lab,
        "terraform",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="aws_s3_bucket.unrelated\n"),
    )
    with pytest.raises(RuntimeError, match="outside"):
        lab.state_addresses()


def test_fresh_backend_without_state_is_empty(monkeypatch):
    lab = Lab("p100-054-test-missing-state")
    monkeypatch.setattr(
        lab,
        "terraform",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=1, stderr="No state file was found!", stdout=""
        ),
    )
    assert lab.state_addresses() == []


def test_other_state_failure_is_not_treated_as_empty(monkeypatch):
    lab = Lab("p100-054-test-broken-state")
    monkeypatch.setattr(
        lab,
        "terraform",
        lambda *args, **kwargs: SimpleNamespace(returncode=1, stderr="invalid state", stdout=""),
    )
    with pytest.raises(RuntimeError, match="unable to read"):
        lab.state_addresses()


def test_drift_removal_checks_exact_label(monkeypatch):
    lab = Lab("p100-054-test-drift")
    monkeypatch.setattr(lab, "outputs", lambda: {"container_ids": {"alpha": "a" * 64}})
    docker = MagicMock(return_value="another-project")
    monkeypatch.setattr(lab, "docker", docker)
    with pytest.raises(RuntimeError, match="label mismatch"):
        lab.remove_owned_alpha()
    assert docker.call_count == 1


def test_plan_denies_other_resources(monkeypatch):
    lab = Lab("p100-054-test-plan")
    mock = MagicMock(
        side_effect=[
            SimpleNamespace(returncode=2, stdout=""),
            SimpleNamespace(
                stdout=json.dumps(
                    {
                        "resource_changes": [
                            {
                                "address": "aws_s3_bucket.unrelated",
                                "change": {"actions": ["create"]},
                            }
                        ]
                    }
                )
            ),
        ]
    )
    monkeypatch.setattr(lab, "terraform", mock)
    with pytest.raises(RuntimeError, match="unapproved"):
        lab.plan("plan.tfplan")


def test_destroy_refuses_tracked_resource_without_label(monkeypatch):
    lab = Lab("p100-054-test-label")
    resource_id = "a" * 64
    state = {
        "values": {
            "root_module": {
                "child_modules": [
                    {
                        "resources": [
                            {
                                "address": 'module.lab.docker_container.app["alpha"]',
                                "type": "docker_container",
                                "values": {"id": resource_id},
                            }
                        ]
                    }
                ]
            }
        }
    }
    monkeypatch.setattr(lab, "terraform", lambda *args: SimpleNamespace(stdout=json.dumps(state)))
    monkeypatch.setattr(lab, "inventory", lambda: {"containers": [], "networks": []})
    monkeypatch.setattr(lab, "docker", lambda *args: resource_id)
    with pytest.raises(RuntimeError, match="ownership label"):
        lab.assert_owned_resources()


def test_untracked_collision_refused(monkeypatch):
    lab = Lab("p100-054-test-collision")
    monkeypatch.setattr(lab, "terraform", lambda *args: SimpleNamespace(stdout="{}"))
    monkeypatch.setattr(lab, "inventory", lambda: {"containers": ["existing"], "networks": []})
    with pytest.raises(RuntimeError, match="untracked"):
        lab.assert_owned_resources()
