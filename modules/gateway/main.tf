# =============================================================================
# FSI Kafka Platform -- Confluent Gateway for Cloud Module
# =============================================================================
# Runs the self-managed Confluent Gateway proxy in a Docker container in front
# of a Confluent Cloud Kafka cluster. Clients keep their existing bootstrap
# address and the gateway forwards to Confluent Cloud, which is what makes
# migration and DR switchover possible without touching client config.
#
# THIS MODULE MANAGES A CONTAINER, NOT A CONFLUENT CLOUD RESOURCE. It uses the
# docker provider against whatever Docker host the provider is pointed at.
# For a production gateway, deploy the same config on Kubernetes via CFK
# instead -- see README.md.
#
# Auth model is PASSTHROUGH: the client presents its Confluent Cloud API key
# and secret, the gateway forwards them unmodified. No credentials live in
# this module or in the rendered config. Auth swapping (client credential ->
# separate gateway-to-broker credential, via secretStores) is deliberately not
# implemented here.
# =============================================================================

terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
    local = {
      source  = "hashicorp/local"
      version = "~> 2.0"
    }
  }
}

locals {
  container_name = var.container_name != "" ? var.container_name : var.gateway_name

  rendered_config_path = (
    var.rendered_config_path != ""
    ? var.rendered_config_path
    : "${path.root}/generated/gateway-${var.gateway_name}.yaml"
  )

  # Under the 'port' strategy each broker node gets its own listener port,
  # allocated contiguously above the bootstrap port. This layout is inferred
  # from Confluent's reference compose file (9192 bootstrap -> 9193/9194/9195
  # for node 0/1/2) rather than from an explicit spec -- see README.md.
  node_port_base = var.node_port_base != null ? var.node_port_base : var.route_bootstrap_port + 1
  node_ids       = range(var.broker_node_id_start, var.broker_node_id_end + 1)
  uses_node_ports = (
    var.broker_identification_strategy == "port" && var.publish_node_ports
  )

  # Confluent Cloud terminates TLS with a publicly trusted certificate, so no
  # truststore is supplied -- the container's system trust store is used.
  # For a private CA upstream, add truststore/keystore blocks here.
  bootstrap_server = merge(
    {
      id       = var.bootstrap_server_id
      endpoint = var.bootstrap_endpoint
    },
    var.upstream_tls ? { ssl = { ignoreTrust = var.upstream_ignore_trust } } : {}
  )

  broker_identification_strategy = (
    var.broker_identification_strategy == "host"
    ? { type = "host", pattern = var.broker_host_pattern }
    : { type = "port" }
  )

  # The whole configuration lives under a single top-level `gateway` key.
  # Built as an HCL object and yamlencode'd so indentation cannot drift.
  gateway_config = {
    gateway = {
      name = var.gateway_name

      streamingDomains = [{
        name = var.streaming_domain_name
        type = "kafka"
        kafkaCluster = {
          name             = var.kafka_cluster_name
          bootstrapServers = [local.bootstrap_server]
          # Without nodeIdRanges the gateway has no listener to map a broker
          # to, and clients fail after the initial metadata response.
          nodeIdRanges = [{
            name  = "default"
            start = var.broker_node_id_start
            end   = var.broker_node_id_end
          }]
        }
      }]

      routes = [{
        name                         = var.route_name
        endpoint                     = "${var.route_advertised_host}:${var.route_bootstrap_port}"
        brokerIdentificationStrategy = local.broker_identification_strategy
        # Every route must bind to a streaming domain and a specific bootstrap
        # server ID within it.
        streamingDomain = {
          name              = var.streaming_domain_name
          bootstrapServerId = var.bootstrap_server_id
        }
        security = {
          auth = "passthrough"
        }
      }]

      admin = {
        port = var.admin_port
        endpoints = {
          metrics = var.admin_metrics_enabled
        }
      }
    }
  }

  gateway_config_yaml = yamlencode(local.gateway_config)
}

# ---------------------------------------------------------------------------
# Rendered configuration -- written for review and diffing.
# The container reads GATEWAY_CONFIG, not this file; it exists so the config
# a change produces is visible in a PR and on the host during triage.
# ---------------------------------------------------------------------------
resource "local_file" "gateway_config" {
  filename        = local.rendered_config_path
  content         = local.gateway_config_yaml
  file_permission = "0644"

  lifecycle {
    precondition {
      condition     = var.broker_identification_strategy != "host" || can(regex("\\$\\(nodeId\\)", var.broker_host_pattern))
      error_message = "broker_identification_strategy = host requires broker_host_pattern to contain the $(nodeId) placeholder (e.g. broker-$(nodeId).kafka.bank.internal:9092)."
    }
    precondition {
      condition     = var.broker_node_id_end >= var.broker_node_id_start
      error_message = "broker_node_id_end must be greater than or equal to broker_node_id_start."
    }
    precondition {
      condition     = var.upstream_tls || !can(regex("confluent\\.cloud", var.bootstrap_endpoint))
      error_message = "upstream_tls must remain true for a Confluent Cloud bootstrap endpoint -- Confluent Cloud only accepts SASL_SSL."
    }
  }
}

# ---------------------------------------------------------------------------
# Gateway image
# ---------------------------------------------------------------------------
resource "docker_image" "gateway" {
  name         = "${var.image_repository}:${var.image_tag}"
  keep_locally = var.keep_image_locally
}

# ---------------------------------------------------------------------------
# Gateway container
# ---------------------------------------------------------------------------
resource "docker_container" "gateway" {
  name    = local.container_name
  image   = docker_image.gateway.image_id
  restart = var.restart_policy

  # Config is passed inline rather than bind-mounted: the container's expected
  # config path is not documented, whereas GATEWAY_CONFIG is what Confluent's
  # own reference compose file uses.
  env = [
    "GATEWAY_CONFIG=${local.gateway_config_yaml}",
    "GATEWAY_LICENSES=${var.gateway_licenses}",
  ]

  # Client bootstrap listener
  ports {
    internal = var.route_bootstrap_port
    external = var.route_bootstrap_port
  }

  # One listener per broker node under the 'port' strategy
  dynamic "ports" {
    for_each = local.uses_node_ports ? local.node_ids : []
    content {
      internal = local.node_port_base + (ports.value - var.broker_node_id_start)
      external = local.node_port_base + (ports.value - var.broker_node_id_start)
    }
  }

  # Admin / metrics listener
  dynamic "ports" {
    for_each = var.publish_admin_port ? [1] : []
    content {
      internal = var.admin_port
      external = var.admin_port
    }
  }

  lifecycle {
    precondition {
      condition     = trimspace(var.gateway_licenses) != ""
      error_message = "gateway_licenses must be set -- Confluent Gateway will not start without a license."
    }
  }

  # Ordering only. The container is configured from GATEWAY_CONFIG, but the
  # rendered file carries the preconditions above, so it must resolve first.
  depends_on = [local_file.gateway_config]
}
