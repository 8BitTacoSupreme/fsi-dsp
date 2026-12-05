# `modules/gateway`

Self-managed [Confluent Gateway for Cloud](https://docs.confluent.io/cloud/current/cp-component/gateway/overview.html)
— a Kafka-protocol-aware proxy that sits between clients and Confluent Cloud.
One module call produces:

- `local_file` (rendered `gateway.yaml`, for review and triage)
- `docker_image` (`confluentinc/confluent-gateway-for-cloud`)
- `docker_container` (the running proxy, configured via `GATEWAY_CONFIG`)

## When to use

The gateway's value is that **clients keep their existing bootstrap address**.
Four FSI patterns depend on that:

| Pattern | What the gateway buys you |
|---|---|
| **Migration to Confluent Cloud** | Point the gateway at CC and leave the on-prem client's `bootstrap.servers` untouched. Avoids the change-advisory-board cycle that a client config change triggers in a regulated shop — often the single longest pole in a migration. |
| **DR switchover** | Repoint the route from the failed region to the healthy one. Complements [ADR-003](../../docs/adr/003-consul-service-discovery.md): Consul flips endpoints for clients that can re-resolve, the gateway covers clients that cannot. |
| **Partner / third-party access** | Expose one controlled endpoint into a private cluster instead of granting network reach to the cluster itself. |
| **Custom domains** | Advertise brokers under your own DNS (`broker-0.kafka.bank.internal`) rather than `pkc-*.confluent.cloud`, which matters where egress allowlists are hostname-based. |

**This module manages a Docker container, not a Confluent Cloud resource.** It
targets a single Docker host — right for demos, local integration testing, and
single-host edge deployments. For a production gateway, run the same
configuration on Kubernetes via CFK
([`co-gateway-deploy`](https://docs.confluent.io/operator/current/gateway/co-gateway-deploy.html));
the `gateway:` config block is the same, only the deployment wrapper differs.

## Usage

```hcl
module "corebanking_gateway" {
  source = "../../modules/gateway"

  gateway_name       = "fsi-corebanking-gw"
  bootstrap_endpoint = "pkc-abc12.us-east-1.aws.confluent.cloud:9092"
  gateway_licenses   = var.confluent_gateway_license

  # Cover every broker in the upstream cluster — a partition leader outside
  # this range is unreachable through the gateway.
  broker_node_id_start = 0
  broker_node_id_end   = 5

  # Clients connect here instead of to Confluent Cloud
  route_advertised_host = "kafka.bank.internal"
  route_bootstrap_port  = 9092
}
```

Custom-domain variant — one hostname per broker instead of one port per broker:

```hcl
module "partner_gateway" {
  source = "../../modules/gateway"

  gateway_name       = "fsi-partner-gw"
  bootstrap_endpoint = "pkc-abc12.us-east-1.aws.confluent.cloud:9092"
  gateway_licenses   = var.confluent_gateway_license

  broker_identification_strategy = "host"
  broker_host_pattern            = "broker-$(nodeId).kafka.bank.internal:9092"
  route_advertised_host          = "kafka.bank.internal"
}
```

Clients then use the gateway's address as `bootstrap.servers` and keep their
existing Confluent Cloud credentials:

```properties
bootstrap.servers=kafka.bank.internal:9092
security.protocol=SASL_SSL
sasl.mechanism=PLAIN
sasl.jaas.config=org.apache.kafka.common.security.plain.PlainLoginModule \
  required username="<CC_API_KEY>" password="<CC_API_SECRET>";
```

## Authentication

Passthrough only. The client presents its Confluent Cloud API key and secret and
the gateway forwards them unmodified, so **no credentials are stored in this
module, in Terraform state, or in the rendered config**. Confluent Cloud remains
the sole authorization authority, which keeps existing RBAC role bindings
(`modules/topic`) authoritative and keeps the gateway out of audit scope for
credential handling.

Auth *swapping* — exchanging the client's credential for a distinct
gateway-to-broker credential held in Vault, AWS Secrets Manager, Azure Key
Vault, or CyberArk Conjur — is supported by the product but deliberately not
implemented here. It needs a `secretStores` block and a per-client credential
mapping, which is a governance design decision, not a module default. See
[gateway security](https://docs.confluent.io/cloud/current/cp-component/gateway/gateway-security.html).

## Broker identification

Kafka clients bootstrap once, then connect directly to the partition leader.
The gateway therefore needs a distinct address per broker:

- **`port`** (default) — one host, one port per broker. Ports are allocated
  contiguously above `route_bootstrap_port`: with the defaults, bootstrap on
  9092 and brokers 0–5 on 9093–9098. Simple, no DNS work; the practical choice
  for local and single-host deployments.
- **`host`** — one hostname per broker, from `broker_host_pattern`. Requires
  wildcard DNS (or six A records) resolving to the gateway. This is the
  production and custom-domain shape.

Widening `broker_node_id_end` after the upstream cluster grows is a routine
change; forgetting to is a silent partial outage, since only the brokers inside
the range are reachable.

## Observability

The admin listener (`19095` by default) exposes a Prometheus metrics endpoint —
see `admin_metrics_url`. Scrape it. The gateway is an added network hop in front
of every producer and consumer, and its own latency and connection counts are
not visible in Confluent Cloud metrics or in client JMX. Mapping into the
per-provider dashboards under `observability/` is not wired up by this module.

## Assumptions not confirmed by Confluent documentation

Three details were inferred rather than read off a spec. Each is called out
inline in `main.tf`. Verify against your gateway version before production use:

1. **Upstream TLS block shape.** The module emits `ssl: { ignoreTrust: false }`
   with no truststore, relying on the container's system trust store for
   Confluent Cloud's publicly trusted certificate. The published examples only
   show the private-CA form with an explicit PKCS12 truststore and password
   file. If the gateway requires an explicit truststore even for public CAs,
   add `truststore` to `local.bootstrap_server`.
2. **In-container config path.** Not documented. The module passes the config
   through the `GATEWAY_CONFIG` environment variable, which is what Confluent's
   own reference compose file in
   [`confluentinc/gateway-images`](https://github.com/confluentinc/gateway-images)
   uses. The rendered `gateway.yaml` is still written to disk (see
   `rendered_config_path`) so config changes are reviewable in a PR — it is not
   mounted.
3. **Node port derivation.** `route_bootstrap_port + 1 + offset`, inferred from
   the reference compose file (9192 bootstrap → 9193/9194/9195 for nodes 0/1/2).
   Override with `node_port_base` if the gateway allocates differently or the
   range collides on the host.

## Notes

- The gateway requires a license (`gateway_licenses` → `GATEWAY_LICENSES`).
  Source it from Vault or a cloud secret manager; the variable is marked
  `sensitive`, but a committed tfvars file would still leak it.
- `image_tag` is pinned (`1.3.2`) rather than tracking `latest`, so a
  `terraform apply` cannot silently change the proxy version in front of
  production traffic.
- `confluentinc/cpc-gateway` is the Confluent Private Cloud variant of the same
  product; set `image_repository` to it when the upstream is CPC rather than
  Confluent Cloud.
- This module is not registered in `MANIFEST.yaml`. Neither are `tableflow`,
  `lakehouse_sink`, or `db_connector` — the manifest's terraform-module section
  has drifted from `modules/` and reconciling it is a separate task.
