# MQ Quickstart: Kafka Connect on Z with IBM MQ in bindings mode

Automates Confluent's *Connect on Z Quickstart*
([reference/connect-on-z-quickstart-2025-08.pdf](reference/connect-on-z-quickstart-2025-08.pdf))
as an Ansible playbook on IBM's `ibm.ibm_zos_core` collection, with:

- one inputs file
- an SSH preflight that fails fast with a readable report
- a build-time lint that rejects every defect found in the original guide

Steps that need another team's authority (RACF, PROCLIB, Kafka permissions)
are generated and staged for that team, never run. The result is two playbook
runs and a short ticket list (`out/<host>/gates.txt`) in place of a multi-day
back-and-forth with the mainframe team.

Target: Confluent's certified **Connect on z/OS 8.1.0** build with the z/OS MQ
connectors (source 12.1.1, sink 2.1.2), IBM Semeru 17/21, z/OS V2R5 or later.
Kafka: **Confluent Platform over mTLS** (the default; Linux on Z in the same
CEC, an adjacent LinuxONE, or distributed on-prem) or **Confluent Cloud** over
SASL_SSL with an API key.

**z/OS level.** Confluent certifies Connect on z/OS with z/OS V2R4 only
(Confluent's Connect on z/OS page, "Certified z/OS Version"), and IBM no longer
services V2R4. The kit requires V2R5 or later because `ibm.ibm_zos_core` 2.1
does. Whether Confluent supports this build on V2R5 or V3R1 is an open question
for Confluent.

**Tarball layout.** The real 8.1.0 archive unpacks to:

- `confluent-connect-8.1.0-zOS/bin/connect-distributed`
- `confluent-connect-8.1.0-zOS/bin/kafka-run-class`
- `confluent-connect-8.1.0-zOS/etc/kafka/`

There are no `.sh` scripts and no `config/` directory. The kit uses these
paths. `tests/fixtures/confluent-zos/layout.txt`, copied from the real listing,
keeps the kit and the archive in step.

Confluent's z/OS page describes a different layout:

- `bin/*.sh` scripts and `./config/`
- `cd confluent-connect-zos`
- `gunzip confluent-8.1.0-zOS.tar.gz`, which is not the archive's name
  (`confluent-connect-8.1.0-zOS.tar.gz`)

## Why Connect on Z

The Connect worker runs as a z/OS UNIX started task. Its Java work is
zIIP-eligible (`-Xifa` is on by default), so it is dispatched on zIIP engines
rather than general processors. Because it runs on the same z/OS image as the
queue manager, the MQ connectors can use **bindings mode**: a cross-memory
connection with no channel and no network hop. Confluent's Connect on z/OS
page notes that "bindings mode is more secure than client mode."

A worker on LinuxONE or Linux on Z can only reach MQ in client mode over a
channel. That is the path in [ADR-009](../../docs/adr/009-linuxone-kafka-offload.md).
Here the worker stays on z/OS. The Kafka brokers it feeds can still run on
Linux on Z or LinuxONE (see [Kafka targets](#kafka-targets)).
This scenario always assumes zIIP and bindings, so the preflight fails when no
zIIP is online.

## Kafka targets

`kafka_target` picks the cluster; for Confluent Platform, `cp_placement` says
where it runs relative to this LPAR.

| `kafka_target` / `cp_placement` | Brokers | Network ticket (owner) | Broker-side constraints |
|---|---|---|---|
| `cp` / `same_cec` (default) | CP on Linux on Z (LPAR or z/VM guest) in this CEC | Path inside the CEC: HiperSockets or SMC-D (systems programmer) | s390x: CP 8.2.0 or later, IBM's Linux on Z entitlement, no FIPS mode, no IPv6 |
| `cp` / `linuxone` | CP on an adjacent LinuxONE | SMC-R over RoCE Express, or OSA (network team) | As `same_cec` |
| `cp` / `distributed` | CP on on-prem x86 or ARM | Routed path and firewall rules (network team) | Confluent's general support matrix |
| `cc` | Confluent Cloud | Outbound to the cluster endpoint (network team) | API key over SASL_SSL |

- **Same worker config for all three CP placements.** The worker reaches the
  brokers' mTLS listener with a PKCS12 client keystore and trusts their CA
  through the RACF key ring. Placement changes only the network ticket and who
  owns it. The kit configures none of the transports named above.
- **The listener has to fit the path.** The brokers must advertise addresses
  this LPAR reaches over that path, and their certificate SANs must cover those
  names. This is item 1 of the Kafka platform team's contract in
  `inputs.example.yml`, and the health check names both failures.
- **s390x constraints** come from Confluent's "Linux on IBM Z (s390x) support"
  list. CP is not supported on z/OS itself; this Connect on z/OS build is the
  z/OS path.
- **Version compatibility.** Confluent documents CP 3.2+ Connect workers as
  compatible with CP 3.0+ brokers, so this 8.1.0 worker can feed 8.2+ s390x
  brokers. CP 8.1.x Community support ended 2026-10-15; Enterprise Standard
  support runs to 2027-10-15.
- **Authorization is generated, not applied.** On `cp`, the build writes
  `out/<host>/kafka/kafka-access.sh` for the Kafka platform team. It contains
  RBAC role bindings (`cp_authorizer: rbac`, through MDS) or ACLs (`acls`) for
  the worker principal:
  - the Connect group and its three internal topics;
  - `_confluent-command`, for the connector license;
  - write on the source topic;
  - read on the sink topic and its `connect-<name>` group.

## The pattern

```
  Ansible controller                     z/OS image (one LPAR)                       Kafka (kafka_target)
  ------------------                     -------------------------------------      --------------------
  inputs.yml + vault.yml                 +-----------------------------------+
    |                                    | KAFCONN started task              |
    |-- 0 preflight.sh ---- ssh -------> |   BPXBATCH PGM bash               |
    |                                    |     start-connect.sh              |
    |-- 1 build: repack, render, lint    |       Connect worker JVM -- zIIP  |
    |                                    |         IBM MQ source (bindings) -+-- cp: SSL (mTLS) :9093 --> topic
    |-- 2 install --- sftp (zos_copy) -> |               ^ cross-memory      |   cc: SASL_SSL   :9092 --> topic
    |-- 3 stage --> HLQ.KAFCONN.CNTL     |         queue manager -- queue    |
    |                                    +-----------------------------------+
    |-- 4-6 start / register / health ---- HTTPS (mTLS) :8083 --> Connect REST API
    |
    +-- GATED (people, not Ansible); out/<host>/gates.txt lists them:
          RACFSTC + RACFRING .... security team
          PROCCOPY .............. systems programmer
          path to the brokers ... systems programmer (same_cec) or network team; inbound 8083
          kafka-access.sh ....... Kafka platform team (cp)
          REST mTLS, no RBAC .... security team (accepts who can call the API)
```

## Steps

| # | Step | Automated? | How | Owner |
|---|---|---|---|---|
| 0 | Preflight | Yes | `preflight.sh` over SSH. Remote checks: z/OS ≥ V2R5 (Confluent certifies V2R4; see **z/OS level** above), Java 17+, bash, IBM Python 3.12+, ZOAU 1.4.x, MQ `java/lib` (libmqjbnd + jars), SCSQAUTH/SCSQANLE, codeset, free space, a TCP connection to every bootstrap broker, online zIIP. Controller checks: the tarball and zip layouts, on `cp` the client keystore, and on `mtls` the five REST API files | you |
| 1 | Build | Yes, controller only | Unpack. Point the launcher shebangs at z/OS bash. Repack as ustar with `--no-xattrs`. Render every file, then lint it. Output goes to `out/<host>/` for review, with `gates.txt` and, on `cp`, `kafka/kafka-access.sh` | you |
| 2 | Install | Yes | `zos_copy` the bundle in binary and extract it untagged. `zos_encode` the two launchers to IBM-1047. Symlink the MQ jars into each connector's `lib/`. Upload the config with per-file encoding. Copy the PKCS12 stores in binary (0600, tagged binary): the Kafka keystore on `cp`, the REST server keystore and client-CA truststore on `mtls` | you |
| 3 | Stage | Yes, own HLQ | `zos_data_set` + `zos_copy` put the PROC and gated jobs in `<HLQ>.KAFCONN.CNTL` and the CA PEM in `<HLQ>.KAFCONN.CACERT`. The run then prints the ticket checklist and stops | you |
| — | RACF | Generated, gated | `RACFSTC` (STARTED profile) and `RACFRING` (CA, key ring, `IRR.DIGTCERT.LISTRING`). Check for a generic LISTRING profile before submitting `RACFRING` (see [Pre-flight considerations](#pre-flight-considerations)) | security team |
| — | PROCLIB | Generated, gated | `PROCCOPY` (IEBCOPY into the target PROCLIB) | systems programmer |
| — | Network | Ticket | The path to every broker for `cp_placement` or Confluent Cloud (the preflight tests each one); inbound REST port (the start step tests it) | systems programmer (`same_cec`) or network team |
| — | Kafka access | Generated, gated (`cp`) | `out/<host>/kafka/kafka-access.sh`: RBAC role bindings or ACLs for the worker principal | Kafka platform team |
| — | zIIP | Check only | The preflight runs `D M=CPU`. Enabling zIIP is a sysprog/licensing decision | sysprog |
| 4 | Start | Yes, after the gates | Read-only gate checks (`mls` PROCLIB, `RLIST STARTED`), then `zos_operator "S KAFCONN"`, then wait for REST | you |
| 5 | Register | Yes | fsi-dsp `ansible/roles/cp_connect`, with the REST CA and this controller's client certificate on `mtls`: `PUT /connectors/{name}/config`, poll status, restart failed tasks | you |
| 6 | Health | Yes | Every connector and task RUNNING, plus failure signatures in the STDOUT/STDERR log files | you |
| 7 | Stop | On demand | `--tags stop` runs `zos_operator "P KAFCONN"` | you |

### Pre-flight considerations

`preflight.sh` runs as the installer's user ID and cannot check these. Settle them before the
gated jobs are submitted.

- **How `IRR.DIGTCERT.LISTRING` is protected today** (security team, before submitting
  `RACFRING`).
  - `RACFRING`'s first step, `DEFPROF`, defines `IRR.DIGTCERT.LISTRING` as a discrete
    `FACILITY` profile with `UACC(NONE)`. The next step permits only the started task's user.
  - RACF uses a discrete profile over any generic profile that covers the same resource. So if
    a generic profile (for example `IRR.DIGTCERT.*`) protects that name today, every other user
    ID that reads a key ring through it loses that access when `RACFRING`'s
    `SETROPTS RACLIST(FACILITY) REFRESH` runs. Its TLS then fails the next time it reads its
    ring.
  - Check with `RLIST FACILITY IRR.DIGTCERT.LISTRING` (the discrete profile if there is one,
    otherwise the generic one that protects it) and
    `RLIST FACILITY IRR.DIGTCERT.LISTRING GENERIC` (the best-fit generic profile, ignoring any
    discrete one).
  - **A discrete profile exists, or no profile does:** submit `RACFRING` as generated. When the
    profile exists, `DEFPROF` ends with `ICH10102I`, as expected.
  - **Only a generic profile protects it:** delete `DEFPROF`, and change the `PERMIT` to name
    the generic profile, with the `GENERIC` operand. That also grants READ on every other
    `IRR.DIGTCERT` resource the generic profile protects.
  - The job's own comments say the same. The corrected guide covers it in Sections 1 and 4.

## Quick start

```bash
cd scenarios/mq-quickstart

# Controller: ansible-core >= 2.16 (required by ibm.ibm_zos_core 2.1)
ansible-galaxy collection install -r requirements.yml -p ./collections

cp inventory.example.yml inventory.yml     # z/OS host, IBM Python + ZOAU paths
cp inputs.example.yml inputs.yml           # the one inputs file; replace every <PLACEHOLDER_...>
ansible-vault create vault.yml             # cp: vault_kafka_keystore_password; cc: vault_kafka_api_key,
                                           # vault_kafka_api_secret; both: vault_confluent_license

# Run 1: preflight -> build -> install -> stage. Stops at the gates and prints the ticket list.
ansible-playbook site.yml -e @inputs.yml -e @vault.yml --ask-vault-pass

# Tickets, listed in out/<host>/gates.txt: RACFSTC + RACFRING (security), PROCCOPY (sysprog),
# the path to the brokers (sysprog or network), kafka/kafka-access.sh (Kafka platform team, cp).
# The jobs are in <HLQ>.KAFCONN.CNTL; copies for the tickets are in out/<host>/jcl/.

# Run 2: start -> register -> health
ansible-playbook site.yml -e @inputs.yml -e @vault.yml --ask-vault-pass \
  -e gates_confirmed=true --tags start,register,health
```

Useful variations:

- `--tags build --skip-tags preflight`: render and lint only, nothing touches z/OS.
- `--tags health`: re-check a running worker.
- `--tags stop`: stop the task.

## Assets

| Path | What it is |
|---|---|
| [reference/connect-on-z-quickstart-2025-08.pdf](reference/connect-on-z-quickstart-2025-08.pdf) | The original quickstart, unchanged (sha256 `4e7a01cd…fac55`) |
| [site.yml](site.yml) | The playbook, with plays tagged `preflight`, `build`, `install`, `stage`, `start`, `register`, `health`, `stop` |
| [tasks/build.yml](tasks/build.yml) | Controller side: input asserts, repack, render, lint |
| [tasks/install.yml](tasks/install.yml) | Bundle transfer, untagged extract, IBM-1047 conversion, MQ jar symlinks, config upload |
| [tasks/stage.yml](tasks/stage.yml) | Staging library, gated members, CA certificate, ticket checklist |
| [tasks/start.yml](tasks/start.yml) | Read-only gate checks, `S`, REST wait |
| [tasks/health.yml](tasks/health.yml) | Connector/task state, log signatures |
| [preflight.sh](preflight.sh) | SSH preflight. Exit 0 = ok, 1 = any FAIL, 2 = usage |
| [inputs.example.yml](inputs.example.yml) | **The inputs file**, with contract blocks for the MQ team and the Kafka platform team |
| [inventory.example.yml](inventory.example.yml) | z/OS host plus the environment block IBM documents for `ibm_zos_core` |
| [vars/derived.yml](vars/derived.yml) | Every path and name, derived once from the inputs |
| [vars/connectors.yml](vars/connectors.yml) | MQ source/sink connector configs (flat PUT bodies) |
| [templates/connect-distributed.properties.j2](templates/connect-distributed.properties.j2) | Distributed worker |
| [templates/connect.env.j2](templates/connect.env.j2) | STDENV: literal `NAME=VALUE` records |
| [templates/start-connect.sh.j2](templates/start-connect.sh.j2) | Start script; sets no environment |
| [templates/connect-log4j2.yaml.j2](templates/connect-log4j2.yaml.j2) | log4j2 with an IBM-1047 Console appender, WARN+ to STDOUT |
| [templates/KAFCONN.jcl.j2](templates/KAFCONN.jcl.j2) | Started-task PROC: BPXBATCH `PGM`, STEPLIB, STDENV, STDOUT/STDERR to z/OS UNIX files |
| [templates/gated/RACFSTC.jcl.j2](templates/gated/RACFSTC.jcl.j2) | Gated: STARTED profile (IKJEFT1B) |
| [templates/gated/RACFRING.jcl.j2](templates/gated/RACFRING.jcl.j2) | Gated: CA add, key ring, connect, LISTRING permit |
| [templates/gated/PROCCOPY.jcl.j2](templates/gated/PROCCOPY.jcl.j2) | Gated: IEBCOPY the PROC into the PROCLIB |
| [templates/kafka-access.sh.j2](templates/kafka-access.sh.j2) | Gated (`cp`): RBAC role bindings or ACLs for the worker principal, for the Kafka platform team |
| [templates/gates.txt.j2](templates/gates.txt.j2) | The ticket list, written to `out/<host>/gates.txt` |
| [tools/zos_lint.py](tools/zos_lint.py) | Lint of everything z/OS reads; one rule per guide defect |
| [filter_plugins/jcl.py](filter_plugins/jcl.py) | Splits long apostrophe-enclosed JCL values per the JCL Reference (fill to col 71, resume col 16) |
| [tests/](tests/) | pytest: lint rules vs verbatim guide excerpts, preflight vs a fake z/OS, a real build run |
| [ansible.cfg](ansible.cfg), [requirements.yml](requirements.yml), [.ansible-lint](.ansible-lint) | Scenario-local config. No sudo become; `ibm.ibm_zos_core` pinned to 2.1.x |
| [.gitignore](.gitignore) | Keeps `out/` (rendered files hold the keystore password or API secret), `collections/` and the site copies (`inputs.yml`, `inventory.yml`, `vault.yml`) out of git |

## What the kit fixes in the original guide

Each defect is a `tools/zos_lint.py` rule. Each rule is proven to fire on a
verbatim excerpt of the guide (`tests/fixtures/guide/`) or an upstream Kafka
file (`tests/fixtures/upstream/`). The build fails if any rendered file
breaks a rule.

| Defect in the guide | Why it breaks | Kit | Rule |
|---|---|---|---|
| Inline comments in `.properties` (`tasks.max=1 # Adjust as needed`; 14 lines in the distributed example alone) | Java properties have no inline comments; the value becomes `1 # Adjust as needed` | Comments on their own lines | P1 |
| `connect.env` written as a shell script (`export`, `$LIBPATH`, `$KAFKA_HOME`, quotes, `#` lines) | BPXBATCH STDENV is one literal `NAME=VALUE` per record: no expansion, no comments | Fully resolved records | E1–E4 |
| `KAFKA_OPTS` set in both the start script and `connect.env` | One silently overwrites the other: you lose either the keyring or the heap | Environment only in STDENV; the start script sets nothing | S1, E5 |
| `KAFKA_CONNECT_PLUGINS` | Nothing reads it (not in `kafka-run-class.sh` at Kafka 3.5 or trunk) | `plugin.path` only | E6 |
| `-XX:+UseG1GC -XX:+UseStringDeduplication` | HotSpot flags. OpenJ9 ignores unknown `-XX:` silently, and `kafka-run-class.sh` injects G1 flags when `KAFKA_JVM_PERFORMANCE_OPTS` is unset | `KAFKA_JVM_PERFORMANCE_OPTS=-Xgcpolicy:gencon …` | E7, E9 |
| Heap in `KAFKA_OPTS` | `connect-distributed.sh` sets `KAFKA_HEAP_OPTS=-Xms256M -Xmx2G` when unset | `KAFKA_HEAP_OPTS` | E10 |
| `CLASSPATH` export of the MQ jars | Confluent: put `com.ibm.mq.allclient.jar` in the connector `lib/`, "do not export the CLASSPATH". IBM: copying MQ jars elsewhere is unsupported | Symlinks into each `lib/` (Connect's `PluginUtils` follows symlinks) | E6 |
| PROC `PARM=` expands to **165** characters | The JCL PARM limit is 100 | `PARM='PGM <bash> <start script>'`, with the resolved length checked | J4 |
| PROC symbolics `JUSER`, `MQHOME` never used; comments past column 71 | Dead parameters; column 72 is the continuation column | No symbolics; every line ≤ 71 | J3, J1 |
| BPXBATCH `SH` | Under `SH`, `/etc/profile` and `.profile` override STDENV | `PGM` | J6 |
| `rest.port=8082`; "default 8082 for distributed" (also on Confluent's z/OS page) | `rest.port` was removed in Kafka 3.0 (present in `WorkerConfig` @2.8, gone @3.0) and is ignored; the listener default is `http://:8083` | `listeners=http://0.0.0.0:<port>` + `rest.advertised.*` | P3 |
| `RACDCERT CERTAUTH ADD('label') DSN(…)` | `ADD()` takes the data set and the label goes in `WITHLABEL()`; there is no `DSN()` keyword. Input must be a cataloged VB sequential data set | Correct syntax; the PEM is staged as VB | J7 |
| No permission to read the key ring | Reading your own ring needs READ on FACILITY `IRR.DIGTCERT.LISTRING`, and `PERMIT` fails on a profile that does not exist (`ICH06004I`, "command processing stops") | `RDEFINE FACILITY IRR.DIGTCERT.LISTRING UACC(NONE)` in its own IKJEFT1B step, then `PERMIT` plus refreshes in RACFRING | — |
| `safkeyring://` without a protocol handler | On Semeru 17/21 that needs `java.protocol.handler.pkgs`; `safkeyringjce://` does not | `safkeyringjce://OWNER/RING` | — |
| `producer.*` security commented out as "inherited"; no `confluent.topic.*` | Connect gives connector producers and consumers only their prefixed settings (Kafka 4.1 `Worker`). The license client does inherit the worker's settings (Confluent's license page); only producers and consumers need prefixes | One security block per target, written for the worker, `producer.` and `consumer.`. The license and its `confluent.topic.*` block are set in the worker, not in the connector configs | P4, C5 |
| `#!/bin/bash` in Kafka's scripts (the guide's own caveat) | z/OS has no `/bin/bash` | Shebangs rewritten during repack | S2 |
| `POST` with a `{"name","config"}` wrapper | `PUT /connectors/{name}/config` takes the flat map and is create-or-update | Flat PUT bodies | C1 |
| Logs to the JES spool; log4j2 without a charset | Confluent's z/OS page: spool truncation, unreadable logs | STDOUT/STDERR to z/OS UNIX files; IBM-1047 charset | L1 |
| Paths mix 7.5.2 and 7.6.1; "IBM Java 10" | No Java 10 exists on z/OS (8, Semeru 11/17/21/25) | One derived path set; Java checked | — |

One thing the guide did not get wrong: on Confluent's page, `.properties` files
are converted to IBM-1047. Stock Java reads properties as ISO-8859-1, so the
kit keeps that as an input (`connect_props_encoding`). The health check names
"Missing required configuration" as the signature of the wrong choice.

## The revised guide (2026-11)

The revised guide is committed as
[reference/connect-on-z-quickstart-revised-2026-11.pdf](reference/connect-on-z-quickstart-revised-2026-11.pdf)
(sha256 `4b1e61c4…8df823`). Its code blocks are in `tests/fixtures/guide-revised/`,
verbatim. `tests/test_lint.py` pins the exact rule set on each one.

The finding counts depend on the rule set:

| Guide | Before this change's rules | With this change's rules |
|---|---|---|
| Original (2025-08), `tests/fixtures/guide/` | 101 findings | 102 (adds P4 `confluent.license`) |
| Revised (2026-11), `tests/fixtures/guide-revised/` | 11 findings | 15 |

On the revised guide, the two connector C4 findings for
`confluent.topic.bootstrap.servers` go, because the license now belongs in the
worker. These remain:

| Rule | Count | Revised-guide defect |
|---|---|---|
| P6 | 4 | `ssl.truststore.location=safkeyringjce://…` on the worker, `producer.`, `consumer.` and `confluent.topic.`. Kafka opens it as a file (`DefaultSslEngineFactory` line 373), so the worker fails at startup |
| J1, J5 | 3, 1 | The PROC's PARM line ends in column 74, so the script path is cut. Both PATHMODE lines end in column 72 |
| P4 | 2 | No `listeners`: the `curl` commands use HTTPS with client certificates, but no HTTPS listener is configured. No `confluent.license` anywhere |
| C4 | 1 | The sink has neither `mq.hostname` nor `mq.connection.list`, which the IBM MQ Sink config reference requires |
| E6 | 1 | `LOG4J_CONFIGURATION_FILE` has no effect. `bin/connect-distributed` sets `-Dlog4j2.configurationFile` when `KAFKA_LOG4J_OPTS` is unset, and Log4j ranks system properties above environment variables |
| E9 | 3 | STDENV lacks `PATH`, `KAFKA_LOG4J_OPTS` and `LOG_DIR` |

No rule catches these, but the corrected guide fixes them:

- It links three MQ jars; Confluent says copy only `com.ibm.mq.allclient.jar`.
- It configures the shipped `etc/kafka/connect-distributed.properties` without
  saying to replace its contents. An edit leaves the shipped
  `confluent.topic.replication.factor=1`.
- It says the license client does not inherit the worker's settings.
- It runs `PERMIT IRR.DIGTCERT.LISTRING` without defining the profile.

[reference/connect-on-z-quickstart-corrected.md](reference/connect-on-z-quickstart-corrected.md)
is the revised guide with those defects fixed. It keeps the revised structure
and wording, and ends with "Changes from the revised PDF", which gives the
evidence for each change. `tests/test_guide.py` lints its 8 marked blocks with
this kit's linter: 0 findings.

## Delivery semantics and FSI notes

- **At-least-once.** Exactly-once on the MQ source needs connector 13.x, a
  state topic and one task; the z/OS-certified source is 12.1.1. Regulatory
  consumers must be idempotent: dedupe on a business key, not on offsets.
- **Confluent Platform authenticates with mTLS**, as the FSI canon asks.
  - The worker, its producers and consumers, and the worker's license client
    share one PKCS12 client keystore. Trust comes from the RACF key ring.
  - The private key sits in a z/OS UNIX file (0600, owned by the started task's
    user), not in RACF or ICSF. Kafka opens `ssl.keystore.location` as a plain
    file path (Kafka 4.1 `DefaultSslEngineFactory`), so a `safkeyringjce://`
    ring cannot be the keystore. Keeping the key in RACF or ICSF would need a
    custom `ssl.engine.factory.class`, which the kit does not provide. Get the
    security team's sign-off on the file.
  - Authorization stays with the Kafka platform team: `kafka-access.sh` lists
    the bindings, and the kit never applies them.
  - **FIPS:** Confluent Platform has no FIPS mode on s390x. A broker tier that
    must run in FIPS mode needs the `distributed` placement today.
- **Confluent Cloud authenticates with SASL/PLAIN and an API key**, as in the
  guide. The FSI canon prefers mTLS or OAuth.
- **Secrets on both targets:**
  - Secrets live in Ansible Vault.
  - Rendered files are 0600 under `out/` (gitignored).
  - Connector configs are stored in the `-configs` topic. They no longer carry
    the license or the license client's credentials, which are in the worker
    properties (0600). The build's C5 rule rejects a connector config that
    carries a license, a `*.password` or a `sasl.jaas.config`. Since CP 8.0.1,
    REST responses mask password fields.
- **License:** set once, in the worker (Confluent's centralized license). The
  worker injects it into each licensed connector when the connector starts.
  - An empty `confluent.license` runs the premium connectors on a 30-day trial
    on either target.
  - A license change takes a rolling worker restart, not a connector PUT.
  - Not verified: that the z/OS build applies the centralized license at
    runtime.
- **Converters are `StringConverter`**, as in the guide. Production canon is
  Avro or Protobuf with Schema Registry.
- **The Connect REST API serves HTTPS and requires a client certificate**
  (`connect_rest_security: mtls`, the default):
  - The REST listener has its own keystore and truststore under
    `listeners.https.`, never the worker's Kafka client keystore.
  - The controller presents a PEM client certificate on start, register and
    health.
  - There is no REST RBAC, so any certificate signed by the truststore's CA has
    full control of the connectors. Use a dedicated CA; the stage step's
    SECURITY gate records that acceptance.
  - Confluent's Connect RBAC REST extension
    (`io.confluent.connect.security.ConnectSecurityExtension`, present in the
    8.1.0 z/OS tarball) would add per-user authorization, but it needs MDS and
    per-connector principals. It is not built.
  - `connect_rest_security: http` keeps a plain-HTTP, unauthenticated API: limit
    inbound access to the controller (the firewall ticket).
- **Ordering:** `tasks.max=1` keeps the queue's order.
- **Logs:** STDOUT carries WARN and above, because the file is opened with
  OAPPEND and never rotates. The full INFO log rolls in
  `<base>/logs/connect.log` (10 × 100 MB).

## Verification

Run from this directory with the Python that has ansible-core 2.16+ and the
collection installed:

```bash
python -m pytest tests -v        # 189 tests
ansible-playbook site.yml -i tests/fixtures/inventory.test.yml \
  -e @tests/fixtures/inputs.test.yml --syntax-check
ansible-lint site.yml tasks vars
shellcheck preflight.sh tests/fixtures/bin/ssh
# and on both rendered modes of out/<host>/kafka/kafka-access.sh (rbac, acls)
```

What the tests prove:

- **`test_lint.py`:**
  - Every rule fires on its guide excerpt or upstream file. The guide PROC's
    PARM is measured at 165 characters; its orphan symbolics are named.
  - S2 fires on Confluent's real z/OS launchers, which have no `.sh` suffix, so
    the linter is proven to examine them.
  - On the revised guide, each of the 7 excerpts fires exactly its expected
    rule set (15 findings in all), and each revised-guide defect has its own
    test.
  - Synthetic inputs cover the rest:
    - P6 on a `listeners.https.` keystore;
    - C5 on a license, a password and a JAAS config;
    - C4 on a sink with neither `mq.hostname` nor `mq.connection.list`;
    - no C4 when the sink has either one.
  - The 11 rendered files are clean.
  - A run that checks zero files exits 2.
- **`test_layout.py`:**
  - Every tarball path the kit names is in `tests/fixtures/confluent-zos/layout.txt`,
    which is copied from the real 8.1.0 listing. The paths are collected from
    `vars/derived.yml`, `tasks/build.yml`, the start script and `preflight.sh`.
  - Each source must yield at least one path.
  - The top directory agrees across `inputs.example.yml`, the test inputs and
    the fixtures.
  - The fake tarball's launchers are the vendored real ones, byte for byte.
- **`test_guide.py`:** every block of
  `reference/connect-on-z-quickstart-corrected.md` marked for lint is
  extracted:
  - the names are exactly the expected 8;
  - all 8 are checked, with 0 findings;
  - the header's sha256 matches the committed revised PDF;
  - the LISTRING `RDEFINE` is a block of its own, ahead of the `racdcert.tso`
    block, which has none: under IKJEFT1B an `RDEFINE` of an existing profile
    would end the step before its `PERMIT`.
- **`test_jcl_filter.py`:** every value length from 4 to 262 characters, in
  three statement layouts, reads back exactly through the linter's
  independent JCL reader.
- **`test_render.py`:** a real `--tags build` run against fake archives. They
  have the real 8.1.0 layout and Confluent's real z/OS launchers
  (`bin/connect-distributed`, `bin/kafka-run-class`). It checks:
  - the PROC and STDENV contents;
  - that the start script parses;
  - that the bundle is POSIX ustar with no pax headers, keeps exec bits and
    shebangs, and leaves jars byte-identical;
  - the jvm_default and sink variants;
  - that a placeholder or an over-long install path stops the build;
  - the `cp` default: the mTLS keystore block for the worker, `producer.` and
    `consumer.`, with no SASL line, and backslashes escaped for `.properties`;
  - `confluent.license` and the license client's `confluent.topic.` block are in
    the worker on both targets;
  - no connector body carries a license, a `confluent.topic.` key, a
    `*.password` or a `sasl.jaas.config`. This holds for `cp` and `cc`, source
    and sink;
  - RACFRING defines `IRR.DIGTCERT.LISTRING` in its own first IKJEFT1B step,
    with the `PERMIT` in the second, which has no `COND=`;
  - the `cc` variant keeps the API-key block. The `cp` fixture leaves the CC
    credentials undefined, and the `cc` run leaves the CP inputs undefined, so
    neither path reads the other's secrets;
  - `kafka-access.sh` in RBAC and ACL modes, with and without the sink; a `cc`
    build leaves no `kafka/`;
  - the network ticket for each placement, the Kafka ticket, and the cacerts
    ticket for `cp` with `jvm_default`;
  - that a bad target choice, a missing keystore, a placeholder principal,
    cluster id or CA label, and a `confluent.cloud` bootstrap on the `cp`
    default each stop the build.
- **`test_rest_security.py`:**
  - The `mtls` default renders `listeners=https://`, `rest.advertised.listener=https`
    and exactly the expected `listeners.https.` set. The REST keystore is never
    the Kafka client keystore, and there is no top-level `ssl.client.auth` or
    truststore.
  - `cc` with `mtls` renders the same REST set.
  - `http` renders today's three lines and reads none of the mTLS-only inputs
    (they are undefined in that run).
  - The SECURITY gate is present for each mode, and backslashes in the REST
    passwords are escaped.
  - Each of these stops the build:
    - a bad `connect_rest_security`;
    - an inputs file from before REST mTLS (it is told to set `http`);
    - a missing, placeholder or empty REST file;
    - a controller key readable by group or others.
  - A static check confirms that install copies every PKCS12 store in binary.
- **`test_rest_api.py`:** the real `register` and `health` plays run against a
  fake Connect REST API (`tests/ansible/fake_connect_rest.py`) that requires a
  client certificate, with test PKI generated per run:
  - register sends the PUT with the controller's certificate, and the body has
    no license and no `confluent.topic.` key;
  - a certificate from another CA fails with the deploy summary;
  - `http` mode reads no mTLS input;
  - health reads status over mTLS.

  `start.yml`'s wait task is checked statically, because it needs z/OS.
- **`test_preflight.py`:**
  - The good image passes all 24 checks (23 on `cc`, which has no keystore; 19
    with `connect_rest_security: http`).
  - A missing, unset or empty REST file fails on `mtls` with its own label, for
    each of the five.
  - Each of 19 broken prerequisites fails with its own `[FAIL]` line.
  - A tarball with the doc page's Apache layout (`bin/*.sh`, `config/`) fails,
    naming the real paths it lacks.
  - A missing, unreadable or empty keystore fails on `cp`.
  - Every bootstrap broker is tested, in one call; a broker without its own
    `OPEN` answer fails.
  - Unparseable output fails.
  - An unreachable host skips the rest.
  - The zIIP assertion downgrades to WARN and says so.
  - The playbook's preflight play renders its environment for both targets.
- **`test_health_patterns.py`:** every log signature compiles, and Kafka 4.1's
  own messages (unreachable node, failed TLS authentication, SAN mismatch,
  authorization) each reach the right hint.
- **Mutation check:** 30 mutations for the original kit and 34 for the Kafka
  targets, each breaking one behavior under test in a scratch copy, all turned
  the suite red. A no-op control stayed green.
  - 31 more cover the real tarball layout, the centralized license, the
    revised-guide rules, RACFRING and the corrected guide.
  - Each one turned the suite red in the test written for that behavior, with
    the same number of tests collected as its green control.
  - A mutant whose anchor is missing aborts as a harness error and never counts
    as a pass.

### Not verified: needs a z/OS LPAR

- Anything `ibm.ibm_zos_core` executes. Module options were checked against
  `ansible-doc` for 2.1.0; behavior was not run.
- BPXBATCH and STDENV behavior on a live system, and z/OS iconv mapping LF to
  NL (X'15') through `zos_copy`.
- Whether Confluent's z/OS build reads IBM-1047 `.properties`. Confluent says
  convert; stock Java reads ISO-8859-1 (`connect_props_encoding`).
- RACF:
  - the jobs themselves;
  - whether `RLIST STARTED KAFCONN.*` works without GENERIC on your release;
  - the authority the installer needs to list the profile (`-e verify_racf=false`
    skips the check and says so).
- That `mls` (ZOAU) output names members the way the start check expects.
- Command output formats (`uname -I`, `D M=CPU`, `zoaversion`, `df -kP`). They
  come from IBM's documented examples, not live captures. Every parser fails
  closed.
- `libmqjbnd*.so` file names in `<mq>/java/lib` (IBM documents only the
  `mqjbnd` library name).
- The MQ sink validator wanting `mq.hostname` in bindings mode on the z/OS
  sink 2.1.2. The sink ships disabled.
- The REST port default in Confluent's z/OS build. The kit sets `listeners=`
  explicitly, so it does not depend on it.
- The REST API over mTLS on z/OS:
  - Jetty on IBM Semeru loading the two PKCS12 stores from z/OS UNIX;
  - the binary copy and `chtag -b` of those stores;
  - a TLS 1.3 client-certificate handshake from the controller;
  - workers forwarding requests to the leader over mTLS (the kit configures one
    `connect_rest_host`).

  The fake REST API tests prove what the controller sends, not what the z/OS
  listener accepts.

### Not verified: needs a Confluent Platform cluster

- The PKCS12 keystore on z/OS:
  - the binary copy;
  - `chtag -b`;
  - Semeru reading a cp_mtls-issued PKCS12 (HmacPBESHA256 MAC) from z/OS UNIX.
- An mTLS session from the z/OS worker to a CP listener, over any of the three
  placements.
- The generated `kafka-access.sh` against a live MDS or broker. Its commands
  follow Confluent's documentation and pass shellcheck; they have not been run.
- HiperSockets, SMC-D, SMC-R and OSA. These appear only as ticket text: the kit
  configures none of them.

## Sources

- **Confluent (via the confluent-docs MCP):**
  - [Connect on z/OS](https://docs.confluent.io/platform/current/connect/connect-zos.html)
  - IBM MQ Source [overview](https://docs.confluent.io/kafka-connectors/ibmmq-source/current/overview.html) and [config](https://docs.confluent.io/kafka-connectors/ibmmq-source/current/source_connector_config.html)
  - IBM MQ Sink [config](https://docs.confluent.io/kafka-connectors/ibmmq-sink/current/connector_config.html)
  - [Connect REST API](https://docs.confluent.io/platform/current/connect/references/restapi.html)
  - [Worker config](https://docs.confluent.io/platform/current/installation/configuration/connect/index.html)
  - [Connect to Confluent Cloud](https://docs.confluent.io/cloud/current/cp-component/connect-cloud-config.html)
  - [License config](https://docs.confluent.io/platform/current/connect/license.html), "Centralized License in the Kafka Connect Worker": the worker injects the license, and the license client uses the worker's settings by default
  - [Versions and interoperability](https://docs.confluent.io/platform/current/installation/versions-interoperability.html), including "Linux on IBM Z (s390x) support"
  - [Configure RBAC for a Connect cluster](https://docs.confluent.io/platform/current/connect/rbac/connect-rbac-connect-cluster.html) and [for a Connect worker](https://docs.confluent.io/platform/current/connect/rbac/connect-rbac-worker.html)
  - [Kafka Connect security basics](https://docs.confluent.io/platform/current/connect/security.html): worker, connector and license topic ACLs, and the REST API TLS section (`listeners.https.` prefix)
  - The IBM MQ Sink config reference above: "Either `mq.hostname` or `mq.connection.list` must be specified"
  - Confluent's `llms.txt` indexes only the Confluent Cloud IBM MQ Source and Sink pages, not these self-managed connector pages
- **Confluent's Connect on z/OS 8.1.0 tarball** (`confluent-connect-8.1.0-zOS.tar.gz`, sha256 `b45874cb…e8fca330`):
  - the full listing (1,610 entries)
  - the real `bin/connect-distributed` (line 76 execs `kafka-run-class`; lines 44-56 set `-Dlog4j2.configurationFile` when `KAFKA_LOG4J_OPTS` is unset) and `bin/kafka-run-class`, vendored in `tests/fixtures/confluent-zos/`
  - `etc/kafka/connect-distributed.properties` (line 82: `confluent.topic.replication.factor=1`)
- **Apache Log4j:** [configuration properties](https://logging.apache.org/log4j/2.x/manual/systemproperties.html), property-source priorities: `SystemPropertiesPropertySource` (0) before `EnvironmentPropertySource` (100)
- **Apache Kafka source:**
  - `bin/kafka-run-class.sh` and `bin/connect-distributed.sh` (3.5, 4.1, trunk)
  - `connect/runtime/.../WorkerConfig.java` (2.8, 3.0) and `RestServerConfig.java` (3.9, 4.0, 4.1)
  - `PluginUtils.java`
  - `FileConfigProvider.java` (4.1)
  - 4.1: `DefaultSslEngineFactory.java` (lines 272-273: no truststore means the JVM default trust; line 373: the store location is opened as a file), `Worker.java`, `NetworkClient.java`, `ControllerApis.java`
- **IBM:**
  - `ibm_zos_core` v2.1.0: `collection-requirements.rst`, `release_notes.rst`, module docs, verified with `ansible-doc`
  - z/OS UNIX: BPXBATCH, `uname`, `chtag`, `ls -T`
  - RACF Command Language Reference: RACDCERT ADD, ADDRING, CONNECT; STARTED class; ADDUSER
  - `IRR.DIGTCERT.LISTRING`
  - IKJEFT1B
  - z/OS 3.1 documentation, used for the RACFRING `RDEFINE`:
    - [PERMIT](https://www.ibm.com/docs/en/zos/3.1.0?topic=syntax-permit-maintain-resource-access-lists): "the name of an existing discrete or generic profile"
    - [ICH06004I](https://www.ibm.com/docs/en/zos/3.1.0?topic=messages-ich06004i): "NOT DEFINED TO RACF … Command processing stops"
    - [ICH10102I](https://www.ibm.com/docs/api/v1/content/SSLTBW_3.1.0/com.ibm.zos.v3r1.icha600/gk00191.htm): "ALREADY DEFINED TO CLASS"
    - TSO/E [Writing JCL for command execution](https://www.ibm.com/docs/api/v1/content/SSLTBW_3.1.0/com.ibm.zos.v3r1.ikjb400/xtmpjcl.htm): a non-zero return code makes IKJEFT1B terminate
  - Semeru on z/OS: JSSE `safkeyringjce`, `file.encoding`
  - OpenJ9: `-XX:` handling, `-Xgcpolicy`
  - MQ 9.4 for z/OS: Java bindings, STEPLIB, `java/lib`
  - Java SDK products on z/OS
