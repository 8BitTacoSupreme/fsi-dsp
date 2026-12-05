---
id: 260806-es8
status: complete
date: 2026-08-06
committed: true
---

# Quick Task 260806-es8: Summary

Added `modules/gateway/` — a Terraform module that runs the self-managed
Confluent Gateway for Cloud proxy in front of a Confluent Cloud Kafka cluster.

## Files created

| File | Contents |
|---|---|
| `modules/gateway/main.tf` | `local_file` (rendered config), `docker_image`, `docker_container`; config assembled as an HCL object and `yamlencode`d |
| `modules/gateway/variables.tf` | 26 inputs with validation; `gateway_licenses` marked sensitive |
| `modules/gateway/outputs.tf` | `client_bootstrap_servers`, `broker_ports`, `admin_metrics_url`, container/image/config refs |
| `modules/gateway/README.md` | Usage, FSI patterns, auth model, broker identification, unverified assumptions |

## Verification

- `terraform fmt -check` — clean
- `terraform validate` — passes
- `terraform console` — rendered config matches the documented `gateway:` schema
  (streamingDomains → kafkaCluster → bootstrapServers/nodeIdRanges; routes →
  brokerIdentificationStrategy/streamingDomain/security; admin)
- Port allocation confirmed: bootstrap 9092, brokers 0–5 → 9093–9098
- Host strategy confirmed: emits `{type: host, pattern: ...}` and the
  `$(nodeId)` precondition fires on a pattern without the placeholder

Not verified: nothing was applied against a Docker host or a live Confluent
Cloud cluster. The three inferred details are listed in the README.

## Corrections to the supplied snippet

The originating snippet would not have produced a running gateway. Missing:
the top-level `gateway:` wrapper, `nodeIdRanges`, `brokerIdentificationStrategy`,
the route→streamingDomain binding, upstream TLS, `security.auth`, and
`GATEWAY_LICENSES`. It also mounted the config to an undocumented in-container
path and published only one port. Full table in `260806-es8-PLAN.md`.

## Not done (deliberate)

- No ADR — this packages an existing Confluent product rather than setting a
  platform architecture default
- `MANIFEST.yaml` untouched — `tableflow`, `lakehouse_sink`, and `db_connector`
  are also unregistered; that drift predates this task
- No `secretStores` / auth swapping — passthrough only

## Amendment 2026-12-04: image bump and commit

- `image_tag` default bumped `1.3.0` → `1.3.2` (Docker Hub: 1.3.1 on
  2026-11-25, 1.3.2 on 2026-12-01). Upstream `confluentinc/gateway-images`
  `v1.3.0...v1.3.2` is dependency bumps and CI changes, plus one runtime change:
  the entrypoint `run` script now `exec`s `gateway-start`, so the gateway is
  PID 1 and receives SIGTERM directly on `docker stop`. The `configure` script
  is byte-identical between the two tags and still reads `GATEWAY_CONFIG` and
  `GATEWAY_LICENSES`, which is how this module configures the container.
- `1.4.0` also exists on Docker Hub; not adopted here (minor version, changes
  not reviewed).
- Verified: `terraform console` resolves the default image to
  `confluentinc/confluent-gateway-for-cloud:1.3.2`; `fmt -check` and `validate`
  pass after the bump.
- Committed on branch `feat/gateway-module`, not `main`.
