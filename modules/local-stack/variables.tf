variable "project_name" {
  type = string
  validation {
    condition     = can(regex("^p100-054-[a-z0-9-]{1,32}$", var.project_name))
    error_message = "The local module requires a unique p100-054- resource prefix."
  }
}
variable "ports" {
  type = object({ alpha = number, beta = number })
  validation {
    condition     = alltrue([for port in values(var.ports) : port >= 1024 && port <= 65535 && floor(port) == port]) && var.ports.alpha != var.ports.beta
    error_message = "Use two distinct integer unprivileged TCP ports."
  }
}
