mock_provider "docker" {}

run "resource_security" {
  command = apply
  module {
    source = "./modules/local-stack"
  }
  variables {
    project_name = "p100-054-security-test"
    ports        = { alpha = 18054, beta = 18055 }
  }
  assert {
    condition     = alltrue([for app in docker_container.app : app.user == "10001:10001" && app.read_only && app.memory == 128 && app.memory_swap == 128 && app.ports[0].ip == "127.0.0.1"])
    error_message = "Both applications need nonroot, read-only, bounded-memory, loopback configuration."
  }
  assert {
    condition     = !docker_network.lab.internal && docker_image.python.keep_locally
    error_message = "Use a dedicated bridge and retain the potentially shared base image on teardown."
  }
}

run "safe_local_defaults" {
  command = apply
  variables {
    project_name = "p100-054-mocked-local"
  }
  assert {
    condition     = output.endpoints == { alpha = "http://127.0.0.1:18054", beta = "http://127.0.0.1:18055" }
    error_message = "Only loopback endpoints may be exposed."
  }
  assert {
    condition     = length(output.container_ids) == 2
    error_message = "The module must create exactly two applications."
  }
}

run "reject_remote_daemon" {
  command = plan
  variables {
    docker_host = "tcp://remote.example:2375"
  }
  expect_failures = [var.docker_host]
}

run "reject_name" {
  command = plan
  variables {
    project_name = "unrelated"
  }
  expect_failures = [var.project_name]
}

run "reject_duplicate_ports" {
  command = plan
  variables {
    ports = { alpha = 18054, beta = 18054 }
  }
  expect_failures = [var.ports]
}
