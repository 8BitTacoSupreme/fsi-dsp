# =============================================================================
# Module Outputs -- Confluent Gateway for Cloud
# =============================================================================

output "client_bootstrap_servers" {
  description = "Value clients set as bootstrap.servers to reach Confluent Cloud through the gateway"
  value       = "${var.route_advertised_host}:${var.route_bootstrap_port}"
}

output "upstream_bootstrap_endpoint" {
  description = "Confluent Cloud endpoint the gateway forwards to"
  value       = var.bootstrap_endpoint
}

output "broker_ports" {
  description = "Per-broker listener ports published on the host (empty when broker_identification_strategy = host)"
  value = local.uses_node_ports ? [
    for node_id in local.node_ids :
    local.node_port_base + (node_id - var.broker_node_id_start)
  ] : []
}

output "admin_metrics_url" {
  description = "Admin metrics endpoint for scraping gateway latency and connection counts (empty when metrics are disabled)"
  value       = var.admin_metrics_enabled ? "http://${var.route_advertised_host}:${var.admin_port}/metrics" : ""
}

output "container_id" {
  description = "Docker container ID of the running gateway"
  value       = docker_container.gateway.id
}

output "container_name" {
  description = "Docker container name of the running gateway"
  value       = local.container_name
}

output "image" {
  description = "Fully qualified gateway image reference in use"
  value       = "${var.image_repository}:${var.image_tag}"
}

output "rendered_config_path" {
  description = "Path to the rendered gateway.yaml written for review (the container is configured from GATEWAY_CONFIG)"
  value       = local_file.gateway_config.filename
}
