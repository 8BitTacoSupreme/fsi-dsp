# =============================================================================
# Module Inputs -- Confluent Gateway for Cloud
# =============================================================================

# ---------------------------------------------------------------------------
# Identity
# ---------------------------------------------------------------------------
variable "gateway_name" {
  description = "Logical gateway name. Also used to name the container and the rendered config file, so it must be unique per gateway instance on a host."
  type        = string
  default     = "fsi-gateway"

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$", var.gateway_name))
    error_message = "gateway_name must be lowercase alphanumeric with hyphens, 3-40 characters, and must not start or end with a hyphen."
  }
}

variable "container_name" {
  description = "Docker container name. Defaults to gateway_name when empty."
  type        = string
  default     = ""
}

# ---------------------------------------------------------------------------
# Image
# ---------------------------------------------------------------------------
variable "image_repository" {
  description = "Gateway image repository. Use confluentinc/confluent-gateway-for-cloud when the upstream is Confluent Cloud; confluentinc/cpc-gateway is the Confluent Private Cloud variant."
  type        = string
  default     = "confluentinc/confluent-gateway-for-cloud"
}

variable "image_tag" {
  description = "Gateway image tag. Pinned rather than 'latest' so a terraform apply cannot silently change the proxy version in front of production traffic."
  type        = string
  default     = "1.3.2"
}

variable "keep_image_locally" {
  description = "Retain the pulled image on terraform destroy. Avoids a re-pull on every rebuild in demo and dev loops."
  type        = bool
  default     = true
}

variable "restart_policy" {
  description = "Docker restart policy. The gateway is stateless, so restarting it is always safe and is preferable to leaving clients without a bootstrap endpoint."
  type        = string
  default     = "unless-stopped"

  validation {
    condition     = contains(["no", "on-failure", "always", "unless-stopped"], var.restart_policy)
    error_message = "restart_policy must be one of: no, on-failure, always, unless-stopped."
  }
}

# ---------------------------------------------------------------------------
# Licensing -- the gateway will not start without a license
# ---------------------------------------------------------------------------
variable "gateway_licenses" {
  description = "Confluent Gateway license key(s), newline-separated for multiple. Supplied to the container as GATEWAY_LICENSES. Source this from Vault / cloud secret manager, never a committed tfvars file."
  type        = string
  sensitive   = true
}

# ---------------------------------------------------------------------------
# Upstream -- the Confluent Cloud cluster being fronted
# ---------------------------------------------------------------------------
variable "streaming_domain_name" {
  description = "Logical name of the streaming domain (the gateway's abstraction over a Kafka cluster). Routes bind to this name."
  type        = string
  default     = "fsi-domain"
}

variable "kafka_cluster_name" {
  description = "Display name for the upstream Kafka cluster inside the gateway config. Cosmetic -- used in gateway logs and metrics labels."
  type        = string
  default     = "confluent-cloud"
}

variable "bootstrap_endpoint" {
  description = "Upstream Confluent Cloud bootstrap endpoint, host:port, with no protocol prefix (e.g. pkc-abc12.us-east-1.aws.confluent.cloud:9092)."
  type        = string

  validation {
    condition     = can(regex("^[a-zA-Z0-9][a-zA-Z0-9._-]*:[0-9]{1,5}$", var.bootstrap_endpoint))
    error_message = "bootstrap_endpoint must be host:port with no scheme (e.g. pkc-abc12.us-east-1.aws.confluent.cloud:9092)."
  }
}

variable "bootstrap_server_id" {
  description = "Identifier for the bootstrap server entry. Routes reference it by this ID, so it must match the route's bootstrapServerId."
  type        = string
  default     = "SASL_SSL-1"
}

variable "upstream_tls" {
  description = "Emit an ssl block on the upstream bootstrap server. Must stay true for Confluent Cloud, which only accepts SASL_SSL. Set false only for a plaintext broker in local testing."
  type        = bool
  default     = true
}

variable "upstream_ignore_trust" {
  description = "Skip upstream certificate verification. Confluent Cloud presents a publicly trusted certificate, so this must stay false outside of throwaway lab testing."
  type        = bool
  default     = false
}

variable "broker_node_id_start" {
  description = "First broker node ID the gateway will route to. Confluent Cloud node IDs start at 0."
  type        = number
  default     = 0
}

variable "broker_node_id_end" {
  description = "Last broker node ID the gateway will route to, inclusive. Must cover every broker in the upstream cluster -- a client partition leader outside this range is unreachable through the gateway."
  type        = number
  default     = 5
}

# ---------------------------------------------------------------------------
# Route -- the endpoint clients connect to
# ---------------------------------------------------------------------------
variable "route_name" {
  description = "Route name. Appears in gateway logs and metrics."
  type        = string
  default     = "fsi-route"
}

variable "route_advertised_host" {
  description = "Hostname clients use to reach the gateway. This value is advertised back to clients, so 0.0.0.0 works only when the client resolves the gateway at that same address (i.e. local testing). Use the gateway's DNS name for anything shared."
  type        = string
  default     = "0.0.0.0"
}

variable "route_bootstrap_port" {
  description = "Port the gateway listens on for client bootstrap connections."
  type        = number
  default     = 9092
}

variable "broker_identification_strategy" {
  description = "How the gateway advertises individual brokers to clients. 'port' gives every broker its own port on one host -- simplest, and the right choice for local and single-host deployments. 'host' gives every broker its own hostname from broker_host_pattern -- required for custom domains and wildcard-DNS deployments."
  type        = string
  default     = "port"

  validation {
    condition     = contains(["port", "host"], var.broker_identification_strategy)
    error_message = "broker_identification_strategy must be either port or host."
  }
}

variable "broker_host_pattern" {
  description = "Advertised broker address template used when broker_identification_strategy = host. Must contain the $(nodeId) placeholder (e.g. broker-$(nodeId).kafka.bank.internal:9092)."
  type        = string
  default     = ""
}

variable "node_port_base" {
  description = "First host port used for per-broker listeners under the 'port' strategy. Defaults to route_bootstrap_port + 1. Override if that range collides with something else on the host."
  type        = number
  default     = null
}

variable "publish_node_ports" {
  description = "Publish the per-broker listener ports on the host. Leave true for the 'port' strategy -- clients cannot reach individual brokers otherwise. Only relevant when broker_identification_strategy = port."
  type        = bool
  default     = true
}

# ---------------------------------------------------------------------------
# Admin listener -- health and Prometheus metrics
# ---------------------------------------------------------------------------
variable "admin_port" {
  description = "Admin listener port, serving health and metrics endpoints."
  type        = number
  default     = 19095
}

variable "admin_metrics_enabled" {
  description = "Expose the admin metrics endpoint. Keep on -- this is the only first-class signal for gateway-added latency and connection counts."
  type        = bool
  default     = true
}

variable "publish_admin_port" {
  description = "Publish the admin port on the host. Set false when the scraper runs on the container network and the admin listener should not be reachable from outside it."
  type        = bool
  default     = true
}

# ---------------------------------------------------------------------------
# Rendered configuration artifact
# ---------------------------------------------------------------------------
variable "rendered_config_path" {
  description = "Where to write the rendered gateway.yaml. Written for review and diffing only -- the container is configured from GATEWAY_CONFIG, not from this file. Defaults to <root>/generated/gateway-<gateway_name>.yaml."
  type        = string
  default     = ""
}
