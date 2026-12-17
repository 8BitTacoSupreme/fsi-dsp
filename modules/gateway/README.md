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
Confluent's official support for production Docker deployments starts at
gateway 1.4.0; this module pins 1.3.2 (see [Notes](#notes)).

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
existing Confluent Cloud credentials. The route has no TLS listener, so the
client side is `SASL_PLAINTEXT`, not `SASL_SSL` (see [Authentication](#authentication)):

```properties
bootstrap.servers=kafka.bank.internal:9092
security.protocol=SASL_PLAINTEXT
sasl.mechanism=PLAIN
sasl.jaas.config=org.apache.kafka.common.security.plain.PlainLoginModule \
  required username="<CC_API_KEY>" password="<CC_API_SECRET>";
```

## Authentication

Passthrough only. The client presents its Confluent Cloud API key and secret and
the gateway forwards them unmodified, so **no credentials are stored in this
module, in Terraform state, or in the rendered config**. Confluent Cloud remains
the sole authorization authority, which keeps existing RBAC role bindings
(`modules/topic`) authoritative.

**The client→gateway hop is unencrypted.** The module configures TLS only on
the gateway→Confluent Cloud hop. The route listener is plaintext, so clients
connect with `SASL_PLAINTEXT` and the SASL/PLAIN API key and secret cross that
hop in cleartext, the same shape as Confluent's
[`simple-passthrough-to-confluent-cloud`](https://github.com/confluentinc/gateway-images/tree/v1.3.2/examples/simple-passthrough-to-confluent-cloud)
example. Keep the gateway on `localhost` or a network segment you already treat
as trusted. Client-facing TLS is not implemented in this module.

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

Two details were inferred rather than read off a spec. Verify against your
gateway version before production use:

1. **Upstream TLS block shape.** The module emits `ssl: { ignoreTrust: false }`
   with no truststore, relying on the container's default trust store for
   Confluent Cloud's publicly trusted certificate. Confluent's Confluent Cloud
   example
   ([`simple-passthrough-to-confluent-cloud/gateway.yaml`](https://github.com/confluentinc/gateway-images/blob/v1.3.2/examples/simple-passthrough-to-confluent-cloud/gateway.yaml))
   relies on the default trust store too, but spells it `ssl: { truststore: }`
   (an empty truststore). Same intent, different shape; the module's form has
   not been run against a live cluster.
2. **Node port derivation.** `route_bootstrap_port + 1 + offset`. Inferred from
   the ports Confluent's example compose files publish, not from a spec: the
   reference compose file maps 9192 bootstrap → 9193–9195 for nodes 0–2, and the
   Confluent Cloud example maps 19092 bootstrap → 19093–19104 for nodes 0–11.
   Override with `node_port_base` if the gateway allocates differently or the
   range collides on the host.

Confirmed since the module was written: **how the container takes its config.**
The image entrypoint (`/etc/confluent/docker/configure`) accepts either
`GATEWAY_CONFIG` (inline YAML, written to `${GATEWAY_TMP_DIR}/gateway-config.yaml`
at startup) or `GATEWAY_CONFIG_FILE` (a path to a mounted file). The module uses
`GATEWAY_CONFIG`. The rendered `gateway.yaml` is still written to disk (see
`rendered_config_path`) so config changes are reviewable in a PR — it is not
mounted.

## Notes

- This module requires `gateway_licenses` (→ `GATEWAY_LICENSES`; enforced by a
  precondition in `main.tf`). The gateway itself does not: Confluent documents
  a trial mode that starts without a license, and an Enterprise license unlocks
  full functionality. Source the license from Vault or a cloud secret manager;
  the variable is marked `sensitive`, but a committed tfvars file would still
  leak it.
- `image_tag` is pinned (`1.3.2`) rather than tracking `latest`, so a
  `terraform apply` cannot silently change the proxy version in front of
  production traffic.
- 1.3.2 is deliberately chosen over the newer 1.4.0. 1.3.2 (2026-12-01) shipped
  after 1.4.0 (2026-11-25) and carries an entrypoint fix that 1.4.0 lacks: the
  start script `exec`s the gateway, so it runs as PID 1 and receives SIGTERM.
  On 1.4.0 the bash script stays PID 1, so `docker stop` most likely waits out
  the stop timeout and SIGKILLs the gateway, dropping client connections rather
  than closing them (read from the script, not tested). 1.4.0's config schema
  and examples are unchanged from 1.3.2. Move to 1.4.x once a patch release
  carries the `exec` fix.
- `confluentinc/cpc-gateway` is the Confluent Private Cloud variant of the same
  product; set `image_repository` to it when the upstream is CPC rather than
  Confluent Cloud.
- This module is not registered in `MANIFEST.yaml`. Neither are `tableflow`,
  `lakehouse_sink`, or `db_connector` — the manifest's terraform-module section
  has drifted from `modules/` and reconciling it is a separate task.
