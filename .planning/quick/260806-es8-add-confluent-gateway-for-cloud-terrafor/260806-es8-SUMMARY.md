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
- `1.4.0` (2026-11-25) is newer than 1.3.2 by version but older by date, and
  was reviewed and rejected: `configure`, `CONFIG_GUIDE.md` and all example
  gateway configs are byte-identical to v1.3.2, but its `run` script lacks the
  `exec` fix, so the gateway is not PID 1 and `docker stop` would fall through
  to SIGKILL (read from the script, not tested). Staying on 1.3.2 until a 1.4.x
  patch carries the fix.

## Amendment 2026-12-04: README corrections

Found while checking 1.4.0 against Confluent's
`examples/simple-passthrough-to-confluent-cloud` (identical at v1.3.2) and the
Confluent Cloud release notes:

- Client example said `security.protocol=SASL_SSL`; the route has no TLS
  listener, so clients use `SASL_PLAINTEXT`. Added a warning that API
  key/secret cross the client→gateway hop in cleartext, and removed the claim
  that passthrough keeps the gateway out of audit scope for credential
  handling.
- "The gateway requires a license" → the module requires one (precondition);
  the gateway has a documented trial mode.
- Unverified assumption #2 (in-container config path) is now confirmed:
  the entrypoint accepts `GATEWAY_CONFIG` or `GATEWAY_CONFIG_FILE`.
- Assumption #1 (upstream TLS) now cites Confluent's CC example, which uses
  `ssl: { truststore: }` rather than the module's `ssl: { ignoreTrust: false }`.
- Assumption #3 (node ports) corroborated by a second example's port map.
- Noted that Confluent's production Docker support starts at 1.4.0.
- Verified: `terraform console` resolves the default image to
  `confluentinc/confluent-gateway-for-cloud:1.3.2`; `fmt -check` and `validate`
  pass after the bump.
- Committed on branch `feat/gateway-module`, not `main`.
