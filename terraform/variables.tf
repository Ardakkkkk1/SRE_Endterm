variable "aws_region" {
  description = "AWS region used for the demo infrastructure."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project prefix for all provisioned resources."
  type        = string
  default     = "sre-ticket-booking"
}

variable "instance_type" {
  description = "EC2 instance type for SRE demo nodes."
  type        = string
  default     = "t3.micro"
}

variable "public_key_path" {
  description = "Path to the SSH public key used for VM access."
  type        = string
  default     = "~/.ssh/id_rsa.pub"
}

variable "node_count" {
  description = "Number of VM nodes for Docker/Kubernetes demo."
  type        = number
  default     = 2
}

