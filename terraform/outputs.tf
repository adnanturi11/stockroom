output "server_ip" {
  value = aws_eip.server.public_ip
}
output "site_url" {
  value = "http://${aws_eip.server.public_ip}"
}
output "grafana_url" {
  value = "http://${aws_eip.server.public_ip}:30300"
}
output "prometheus_url" {
  value = "http://${aws_eip.server.public_ip}:30090"
}
