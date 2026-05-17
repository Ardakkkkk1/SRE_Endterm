# Terraform Provisioning

This directory contains cloud infrastructure provisioning for the SRE Ticket Booking project.

It provisions:

- VPC and public subnet
- Internet gateway and route table
- Security group for SSH, frontend, Prometheus, and Grafana
- Two Ubuntu VM nodes by default
- SSH key pair

Example:

```bash
terraform init
terraform plan
terraform apply
terraform output node_public_ips
```

The resulting public IPs can be copied into `ansible/inventory.ini`.
