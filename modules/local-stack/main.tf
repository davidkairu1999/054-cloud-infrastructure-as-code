terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "= 4.7.0"
    }
  }
}

resource "docker_network" "lab" {
  name     = "${var.project_name}-network"
  driver   = "bridge"
  internal = false
  labels {
    label = "org.project100.project"
    value = var.project_name
  }
  labels {
    label = "org.project100.mission"
    value = "054"
  }
}

resource "docker_image" "python" {
  name         = "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
  keep_locally = true
}

resource "docker_container" "app" {
  for_each      = var.ports
  name          = "${var.project_name}-${each.key}"
  image         = docker_image.python.image_id
  command       = ["python", "-c", file("${path.module}/server.py")]
  env           = ["P100_SERVICE=${each.key}", "PYTHONDONTWRITEBYTECODE=1", "PYTHONUNBUFFERED=1"]
  user          = "10001:10001"
  read_only     = true
  memory        = 128
  memory_swap   = 128
  cpu_shares    = 128
  restart       = "no"
  must_run      = true
  wait          = true
  wait_timeout  = 90
  security_opts = ["no-new-privileges:true"]
  capabilities {
    drop = ["ALL"]
  }
  ports {
    internal = 8000
    external = each.value
    ip       = "127.0.0.1"
  }
  networks_advanced {
    name = docker_network.lab.id
  }
  healthcheck {
    test         = ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2)"]
    interval     = "3s"
    timeout      = "3s"
    start_period = "3s"
    retries      = 20
  }
  log_opts = { "max-size" = "1m", "max-file" = "1" }
  labels {
    label = "org.project100.project"
    value = var.project_name
  }
  labels {
    label = "org.project100.mission"
    value = "054"
  }
}
