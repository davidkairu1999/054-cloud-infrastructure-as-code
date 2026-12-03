variable "docker_host" {
  type        = string
  description = "Explicit local Unix socket discovered from a selected Docker context."
  default     = "unix:///var/run/docker.sock"
  validation {
    condition     = can(regex("^unix:///[^\\n]+$", var.docker_host))
    error_message = "Only an explicit local Unix Docker endpoint is allowed."
  }
}

variable "project_name" {
  type        = string
  default     = "p100-054-local"
  description = "Unique mission-owned Docker resource prefix."
  validation {
    condition     = can(regex("^p100-054-[a-z0-9-]{1,32}$", var.project_name))
    error_message = "Use p100-054- followed by 1–32 lowercase letters, digits or hyphens."
  }
}

variable "ports" {
  type        = object({ alpha = number, beta = number })
  default     = { alpha = 18054, beta = 18055 }
  description = "Two distinct unprivileged loopback ports."
  validation {
    condition     = alltrue([for port in values(var.ports) : port >= 1024 && port <= 65535 && floor(port) == port]) && var.ports.alpha != var.ports.beta
    error_message = "Ports must be distinct integers from 1024 to 65535."
  }
}
