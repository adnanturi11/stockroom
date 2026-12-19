variable "region" {
  type        = string
  default     = "us-east-1"
  description = "AWS region"
}

variable "project" {
  type    = string
  default = "stockroom"
}

variable "instance_type" {
  type        = string
  default     = "t3.medium" # 2 vCPU, 4 GB: enough for k3s + the app + Prometheus + Grafana
  description = "EC2 size"
}

variable "admin_cidr" {
  type        = string
  description = "Your public IP as a /32, for example 203.0.113.7/32 (SSH, Kubernetes API, Grafana)"
}

variable "public_key_path" {
  type    = string
  default = "~/.ssh/stockroom.pub"
}

variable "private_key_path" {
  type    = string
  default = "~/.ssh/stockroom"
}

variable "ssh_cidr" {
  type        = string
  default     = ""
  description = "Who may reach SSH. Empty means the same as admin_cidr."
}
