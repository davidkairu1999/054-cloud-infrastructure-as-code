output "endpoints" {
  value = { for name, port in var.ports : name => "http://127.0.0.1:${port}" }
}
output "container_ids" {
  value = { for name, container in docker_container.app : name => container.id }
}
output "network_id" {
  value = docker_network.lab.id
}
