provider "docker" {
  host = var.docker_host
}

# The AWS module is intentionally absent from this apply graph.
# Its only caller is a Terraform test with mock_provider "aws".
module "lab" {
  source       = "./modules/local-stack"
  project_name = var.project_name
  ports        = var.ports
}
