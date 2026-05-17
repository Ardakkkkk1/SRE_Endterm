output "node_public_ips" {
  description = "Public IP addresses for Ansible inventory."
  value       = aws_instance.nodes[*].public_ip
}

output "frontend_url" {
  description = "Frontend URL after Ansible deploys the Docker stack."
  value       = "http://${aws_instance.nodes[0].public_ip}:8080"
}

output "grafana_url" {
  description = "Grafana URL."
  value       = "http://${aws_instance.nodes[0].public_ip}:3001"
}

output "prometheus_url" {
  description = "Prometheus URL."
  value       = "http://${aws_instance.nodes[0].public_ip}:9090"
}
