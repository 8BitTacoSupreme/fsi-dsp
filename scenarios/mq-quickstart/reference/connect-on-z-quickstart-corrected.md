# Confluent Connect on Z with IBM MQ Quickstart (corrected)

This is a corrected edition of *Confluent Connect on Z with IBM MQ Quickstart (Revised)*.

- Source PDF: [connect-on-z-quickstart-revised-2026-11.pdf](connect-on-z-quickstart-revised-2026-11.pdf), 9 pages, sha256 `4b1e61c4f643c8c99f776adce530fb757e3b9ba2b72d0f8b8e350ee20f8df823`.
- Structure and wording follow the revised PDF. Only the changes listed in [Changes from the revised PDF](#changes-from-the-revised-pdf) differ from it.
- Every file a reader copies to z/OS has a lint marker on the line before its code block. `tests/test_guide.py` extracts each marked block and runs the kit's `tools/zos_lint.py` on it. Each block must report 0 findings.

Setting up Confluent Connect on z/OS (8.1.0+) to integrate CICS, IMS, VSAM, and legacy applications
with IBM MQ in bindings mode, leveraging zIIP offload to feed Confluent Platform or Confluent Cloud.

> **Architecture Overview:** The Connect worker runs as a z/OS UNIX started task (`KAFCONN`) under
> `BPXBATCH`. Because the worker runs on the same z/OS LPAR as the queue manager, the IBM MQ
> Source (12.1.1+) and Sink (2.1.2+) connectors communicate in bindings mode—a cross-memory
> connection requiring no MQ channel or network hop. Java execution is zIIP-eligible (`-Xifa` enabled
> by default), offloading workload from general-purpose CPs while routing events over mTLS
> (Confluent Platform) or SASL_SSL (Confluent Cloud) to downstream analytics and operational
> stores.

> **Delivery semantics:** The certified z/OS source connector is 12.1.1 (Confluent's Connect on
> z/OS page). Configured as in this guide, it delivers **at least once**: that is the IBM MQ
> Source connector's default. Exactly once needs `exactly.once.source.support=enabled` on every
> worker, `state.topic.name` and a single task. This guide does not configure that, and it is
> not verified on the z/OS 12.1.1 build. Plan for duplicates after a restart or failover. Every
> downstream consumer must be idempotent, for example by deduplicating on the MQ message ID. In
> financial services, treat that as a requirement: a duplicated payment or report record is an
> error, not noise.

## 1. Prerequisites & Target Matrix

### System & Runtime Environment

- **Operating System:** z/OS V2R5 or newer with z/OS UNIX System Services (USS) active.
  - Confluent certifies Connect on z/OS with z/OS V2R4 only (Confluent's Connect on z/OS page,
    "Certified z/OS Version"). IBM no longer services V2R4.
  - This guide and the fsi-dsp kit require V2R5 or later: the kit's `ibm.ibm_zos_core` 2.1
    collection supports V2R5 and later.
  - Whether Confluent supports Connect on z/OS on V2R5 or V3R1 is an open question for Confluent.
- **Java Runtime:** IBM Semeru Runtime Certified Edition for z/OS, Java 17 or 21 (64-bit). Note the
  installation path for `JAVA_HOME` (e.g., `/usr/lpp/java/J17.0_64`).
- **zIIP Processors:** Online zIIP capacity verified via operator command `D M=CPU`.
- **IBM MQ for z/OS:** Local Queue Manager on the same LPAR, with native JNI libraries
  (`libmqjbnd*.so`) in `<mq_install>/java/lib` and MVS datasets `SCSQAUTH` and `SCSQANLE`
  available for `STEPLIB`.
- **Access & Storage:** SSH/SFTP access, a USS functional user ID (e.g., `KAFUSER`) with an OMVS
  segment, shell execution permissions (full path to z/OS `bash`), ~5 GB free USS disk space, and
  `REGION=0M` authorization for a 2 GB–4 GB Java heap.
- **RACF pre-flight check (security administrator, before Section 4):** find out how
  `IRR.DIGTCERT.LISTRING` is protected today. Section 4 defines it as a discrete `FACILITY` profile
  with `UACC(NONE)`. If only a generic profile protects it now, the new discrete profile takes over,
  and every other user ID that reads a key ring through the generic profile loses that access.
  Section 4, Step 1, gives the check and what to do.

### Kafka Target Topologies

| Target / Placement | Broker Environment | Network Path & Listener | Authentication & Constraints |
|---|---|---|---|
| Confluent Platform (Same CEC) | Linux on Z (LPAR or z/VM guest) in the same CEC | HiperSockets or SMC-D (Port 9093) | mTLS (PKCS12 keystore + RACF CA ring); CP 8.2.0+ on s390x, no FIPS mode, no IPv6 |
| Confluent Platform (Adjacent LinuxONE) | LinuxONE partition adjacent to the z/OS CEC | SMC-R over RoCE Express or OSA (Port 9093) | mTLS (PKCS12 keystore + RACF CA ring); CP 8.2.0+ on s390x, no FIPS mode, no IPv6 |
| Confluent Platform (Distributed) | On-premises x86 or ARM cluster | Routed TCP/IP & firewall rules (Port 9093) | mTLS (PKCS12 keystore + RACF CA ring); supports FIPS-enabled broker tiers |
| Confluent Cloud (Managed SaaS) | Confluent Cloud dedicated or standard cluster | Outbound internet/private link (Port 9092) | SASL_SSL (`PLAIN`) with Cluster API Key and Secret |

### Network Ports & System Details Required

- **Kafka Cluster:** Bootstrap server addresses and ports (`9093` for CP mTLS or `9092` for Confluent
  Cloud), broker CA certificate (PEM), and either a PKCS12 client keystore (CP) or API Key/Secret
  (Confluent Cloud).
- **IBM MQ:** Queue Manager name(s), source/destination queue name(s), and MQ USS installation
  path.
- **Connect REST API:** Default port 8083 for both standalone and distributed modes (configured
  explicitly via `listeners`). Inbound access to port 8083 is required from administrative
  controllers.

## 2. Software Setup & File Preparation

### Prepare Confluent Connect & Connectors Off-Platform

Older tar utilities on z/OS UNIX can fail on PAX extended attributes generated on Linux or macOS.
Unpack the Confluent Connect on z/OS archive locally, rewrite script shebangs to match your z/OS
bash path (z/OS does not ship `/bin/bash`), and repackage as a clean POSIX ustar archive without
extended attributes:

Local Workstation (Bash)

```bash
# 1. Unpack the certified Connect on z/OS tarball
tar -xzvf confluent-connect-8.1.0-zOS.tar.gz

# 2. Point launcher shebangs to the z/OS bash binary path
for script in confluent-connect-8.1.0-zOS/bin/*; do
  if head -n 1 "$script" | grep -q '^#!/bin/bash'; then
    sed -i.bak '1s|^#!/bin/bash|#!/usr/lpp/IBM/foz/v1r1/bin/bash|' "$script" && rm -f "${script}.bak"
  fi
done

# 3. Repackage as POSIX ustar without extended attributes
tar --format=ustar --no-xattrs -cf confluent-connect-8.1.0-zOS.tar confluent-connect-8.1.0-zOS
```

### Transfer & Extract on z/OS UNIX

1. Transfer `confluent-connect-8.1.0-zOS.tar` and the extracted IBM MQ Source (`12.1.1+`) and
   Sink (`2.1.2+`) connector archives to your USS installation directory (e.g., `/u/kafconn/confluent`
   and `/u/kafconn/connectors`) using binary mode (SFTP).
2. Extract the archive on z/OS UNIX without file tagging so JARs and binary assets remain unaltered:

   ```bash
   cd /u/kafconn/confluent
   tar -xf confluent-connect-8.1.0-zOS.tar
   ```

3. **EBCDIC Conversion (IBM-1047):** Convert launcher scripts in `bin/`, environment files, and log4j2
   configuration files to IBM-1047 using `iconv` (and tag them with `chtag -tc IBM-1047`). Keep
   JARs, PKCS12 keystores/truststores (`0600` permissions, tagged binary with `chtag -b`), and
   shared libraries in binary/ASCII. Note that Java `.properties` files may be encoded in either IBM-1047
   (per Confluent z/OS packaging) or ISO-8859-1 depending on your JVM `file.encoding`;
   verify during startup.

### Link IBM MQ Native Libraries & JARs

Do not export IBM MQ JARs in the global `CLASSPATH`, as doing so bypasses Kafka Connect's plugin
classloader isolation. Likewise, do not copy IBM MQ JARs out of their SMP/E-managed directory.
Instead:

- Include `<mq_install>/java/lib` in `LIBPATH` (configured in `connect.env` in Section 5) so the
  JVM loads `libmqjbnd.so` / `libmqjbnd64.so`.
- Create a symbolic link inside each connector's `lib/` directory pointing to the MQ client JAR
  (Connect's PluginUtils follows symlinks cleanly). Link `com.ibm.mq.allclient.jar` only: the IBM MQ
  connector pages say to install only that JAR.

```bash
ln -s /usr/lpp/mqm/V9R4M0/java/lib/com.ibm.mq.allclient.jar /u/kafconn/connectors/mq-source/lib/
# Repeat for /u/kafconn/connectors/mq-sink/lib/ if deploying the sink connector
```

If the connector log then shows a `ClassNotFoundException` for a `com.ibm.mq.jms` or
`com.ibm.mq.jmqi` class, link `com.ibm.mqjms.jar` and `com.ibm.mq.jmqi.jar` the same way.

## 3. Worker & Connector Configuration

Java `.properties` files do not support inline comments; a `#` character placed after a value is
parsed as part of the property string itself. Always place comments on their own standalone lines.

### Distributed Worker Configuration (Recommended for Production)

In Apache Kafka 3.0+, `rest.port` was removed and the default REST listener port is `8083`.
Configure `listeners` and `rest.advertised.*` explicitly. Furthermore, Connect does not
pass the worker's security properties to connector producers and consumers: define the security
block for the worker and again under the `producer.` and `consumer.` prefixes. The Confluent
license client is different. It inherits the worker's settings (Confluent's license page), so the
`confluent.topic.` block below is optional; it is written out to make the license client's identity
explicit.

The broker CA is trusted through the RACF key ring, which the JVM reads as its default trust
store (`KAFKA_OPTS` in `connect.env`, Section 5). No prefix sets `ssl.truststore.*`: Kafka opens
`ssl.truststore.location` as a file, so it cannot name a key ring.

The REST API listens on HTTPS and requires a client certificate. Its own keystore and truststore
are set under the `listeners.https.` prefix and are separate from the Kafka client keystore.
Without that prefix the REST listener would reuse the worker's `ssl.*` settings. With mTLS alone the
REST API does no authorization: any client certificate signed by a CA in `rest-client-ca.p12` has
full control of the REST API. There is no REST RBAC in this setup.

**Replace the contents of** `etc/kafka/connect-distributed.properties` with the following (Confluent
Platform mTLS Default). Do not edit the shipped file in place: it sets
`confluent.topic.replication.factor=1`, which would survive an edit.

<!-- lint: connect-distributed.properties -->
```properties
# Kafka Cluster Connection (Confluent Platform mTLS)
bootstrap.servers=broker1.example.com:9093,broker2.example.com:9093
security.protocol=SSL
ssl.keystore.type=PKCS12
ssl.keystore.location=/u/kafconn/security/kafka-client.p12
ssl.keystore.password=YOUR_KEYSTORE_PASSWORD
ssl.key.password=YOUR_KEYSTORE_PASSWORD
ssl.endpoint.identification.algorithm=https

# Producer Overrides (Source Connectors)
producer.security.protocol=SSL
producer.ssl.keystore.type=PKCS12
producer.ssl.keystore.location=/u/kafconn/security/kafka-client.p12
producer.ssl.keystore.password=YOUR_KEYSTORE_PASSWORD
producer.ssl.key.password=YOUR_KEYSTORE_PASSWORD

# Consumer Overrides (Sink Connectors)
consumer.security.protocol=SSL
consumer.ssl.keystore.type=PKCS12
consumer.ssl.keystore.location=/u/kafconn/security/kafka-client.p12
consumer.ssl.keystore.password=YOUR_KEYSTORE_PASSWORD
consumer.ssl.key.password=YOUR_KEYSTORE_PASSWORD

# Confluent License (centralized in the worker; licensed connectors inherit it)
# Leave confluent.license empty only for a trial.
confluent.license=YOUR_CONFLUENT_LICENSE_KEY
confluent.topic.bootstrap.servers=broker1.example.com:9093,broker2.example.com:9093
confluent.topic.replication.factor=3
confluent.topic.security.protocol=SSL
confluent.topic.ssl.keystore.type=PKCS12
confluent.topic.ssl.keystore.location=/u/kafconn/security/kafka-client.p12
confluent.topic.ssl.keystore.password=YOUR_KEYSTORE_PASSWORD
confluent.topic.ssl.key.password=YOUR_KEYSTORE_PASSWORD

# Converters (Replace with Avro/Protobuf + Schema Registry in production)
key.converter=org.apache.kafka.connect.storage.StringConverter
value.converter=org.apache.kafka.connect.storage.StringConverter

# Connect Cluster Coordination Topics
group.id=connect-zos-cluster
offset.storage.topic=connect-offsets
offset.storage.replication.factor=3
offset.storage.partitions=25
config.storage.topic=connect-configs
config.storage.replication.factor=3
config.storage.partitions=1
status.storage.topic=connect-status
status.storage.replication.factor=3
status.storage.partitions=5

# Plugin Path
plugin.path=/u/kafconn/connectors/mq-source,/u/kafconn/connectors/mq-sink

# REST API (HTTPS, client certificate required, separate REST stores)
listeners=https://0.0.0.0:8083
rest.advertised.listener=https
rest.advertised.host.name=zos-lpar.example.com
rest.advertised.port=8083
listeners.https.ssl.keystore.type=PKCS12
listeners.https.ssl.keystore.location=/u/kafconn/security/rest-server.p12
listeners.https.ssl.keystore.password=YOUR_REST_KEYSTORE_PASSWORD
listeners.https.ssl.key.password=YOUR_REST_KEYSTORE_PASSWORD
listeners.https.ssl.truststore.type=PKCS12
listeners.https.ssl.truststore.location=/u/kafconn/security/rest-client-ca.p12
listeners.https.ssl.truststore.password=YOUR_REST_TRUSTSTORE_PASSWORD
listeners.https.ssl.client.auth=required
listeners.https.ssl.endpoint.identification.algorithm=https
```

> **Note for Confluent Cloud targets:** Replace the SSL blocks above with `security.protocol=SASL_SSL`,
> `sasl.mechanism=PLAIN`, and
> `sasl.jaas.config=org.apache.kafka.common.security.plain.PlainLoginModule required username="YOUR_API_KEY" password="YOUR_API_SECRET";`
> for the worker and the `producer.` and `consumer.` prefixes, and for `confluent.topic.` if you keep that block.
> Also drop the two `-Djavax.net.ssl.trustStore*` flags from `KAFKA_OPTS` (Section 5), unless the ring
> also holds the CA that signs Confluent Cloud's certificates. Without them the JVM's default
> `cacerts` applies.

### Registering Connectors via REST API (Idempotent PUT)

In distributed mode, register and update connectors using `PUT /connectors/{name}/config` with a
flat JSON configuration map (do not wrap the payload in `{"name": ..., "config": ...}`). The
license is not in these bodies. The worker injects it, and connector configs are stored in the
`connect-configs` topic.

#### Register IBM MQ Source Connector (Bindings Mode)

<!-- lint: mq-source-connector.json -->
```json
{
  "connector.class": "io.confluent.connect.ibm.mq.IbmMQSourceConnector",
  "tasks.max": "1",
  "kafka.topic": "YOUR_KAFKA_DESTINATION_TOPIC",
  "mq.queue.manager": "YOUR_QMGR_NAME",
  "mq.transport.type": "bindings",
  "jms.destination.name": "YOUR_MQ_SOURCE_QUEUE_NAME",
  "jms.destination.type": "queue",
  "key.converter": "org.apache.kafka.connect.storage.StringConverter",
  "value.converter": "org.apache.kafka.connect.storage.StringConverter"
}
```

```bash
curl -X PUT -H "Content-Type: application/json" \
  --cacert rest-ca.pem --cert controller.pem --key controller.key \
  --data @mq-source-connector.json \
  https://zos-lpar.example.com:8083/connectors/my-mq-source-connector/config
```

#### Register IBM MQ Sink Connector (Bindings Mode)

The IBM MQ Sink configuration reference requires `mq.hostname` or `mq.connection.list` and makes no
exception for bindings mode. Bindings mode does not connect through it. `mq.hostname=localhost`
satisfies the requirement. Whether the z/OS sink 2.1.2 validator accepts it is not verified.

<!-- lint: mq-sink-connector.json -->
```json
{
  "connector.class": "io.confluent.connect.jms.IbmMqSinkConnector",
  "tasks.max": "1",
  "topics": "YOUR_KAFKA_SOURCE_TOPIC",
  "mq.queue.manager": "YOUR_QMGR_NAME",
  "mq.transport.type": "bindings",
  "mq.hostname": "localhost",
  "jms.destination.name": "YOUR_MQ_DESTINATION_QUEUE_NAME",
  "jms.destination.type": "queue",
  "key.converter": "org.apache.kafka.connect.storage.StringConverter",
  "value.converter": "org.apache.kafka.connect.storage.StringConverter"
}
```

```bash
curl -X PUT -H "Content-Type: application/json" \
  --cacert rest-ca.pem --cert controller.pem --key controller.key \
  --data @mq-sink-connector.json \
  https://zos-lpar.example.com:8083/connectors/my-mq-sink-connector/config
```

**Standalone Mode Option:** For local testing, place the flat key-value pairs above (plus
`name=my-mq-source-connector`) into `etc/kafka/mq-source.properties` and run
`./connect-standalone ../etc/kafka/connect-standalone.properties ../etc/kafka/mq-source.properties` with
`offset.storage.file.filename=/u/kafconn/data/connect.offsets`.

## 4. RACF Key Ring & Started Task Security

Manage trusted Certificate Authorities centrally in RACF so IBM Semeru validates broker TLS
certificates through JCERACFKS. Note that `RACDCERT ADD` takes the cataloged variable-blocked (VB)
sequential dataset name as its positional argument and specifies the certificate label via
`WITHLABEL()`.

### Step 1: Add Broker CA, Create Key Ring, and Grant LISTRING Access

Stage the PEM-encoded broker CA certificate into a cataloged VB sequential dataset (e.g.,
`KAFUSER.KAFCONN.CACERT`), then have your security administrator run two IKJEFT1B job steps.

Job step 1 defines the LISTRING profile, on its own:

```text
RDEFINE FACILITY IRR.DIGTCERT.LISTRING UACC(NONE)
```

Job step 2 adds the CA, creates the ring and grants access. Give it no `COND=`, so it runs
whatever step 1 returns.

RACF Commands (TSO / IKJEFT1B)

<!-- lint: racdcert.tso -->
```text
RACDCERT CERTAUTH ADD('KAFUSER.KAFCONN.CACERT') +
  WITHLABEL('KAFKA.BROKER.ROOT.CA') TRUST

RACDCERT ADDRING(KafkaRing) ID(KAFUSER)

RACDCERT CONNECT(CERTAUTH LABEL('KAFKA.BROKER.ROOT.CA') +
  RING(KafkaRing) USAGE(CERTAUTH)) ID(KAFUSER)

PERMIT IRR.DIGTCERT.LISTRING CLASS(FACILITY) ID(KAFUSER) ACCESS(READ)
SETROPTS RACLIST(DIGTCERT DIGTRING FACILITY) REFRESH
```

- `PERMIT` needs the profile to exist. On an undefined profile RACF issues
  `ICH06004I ... NOT DEFINED TO RACF` and command processing stops. Step 1 defines it first.
- If the profile already exists, `RDEFINE` ends with `ICH10102I ... ALREADY DEFINED` and a non-zero
  return code. IKJEFT1B ends a step at the first non-zero return code, so an `RDEFINE` among the
  step 2 commands would stop that step before the `PERMIT`. In its own step, it ends only step 1.

**Before step 1, check for a generic profile.** RACF uses a discrete profile over any generic
profile that covers the same resource. If a generic `FACILITY` profile (for example
`IRR.DIGTCERT.*`) protects `IRR.DIGTCERT.LISTRING` today, step 1 replaces it, for that resource,
with a profile that only `KAFUSER` is permitted to. Every other user ID that reads a key ring
through the generic profile, by its UACC or its access list, loses that access when the step 2
refresh runs (at once, if `FACILITY` is not RACLISTed). Its TLS then fails the next time it reads
its ring. Check first:

```text
RLIST FACILITY IRR.DIGTCERT.LISTRING
RLIST FACILITY IRR.DIGTCERT.LISTRING GENERIC
```

- The first command lists the discrete profile if there is one, and otherwise the generic profile
  that protects the resource. The second lists the best-fit generic profile and ignores any
  discrete one.
- **A discrete `IRR.DIGTCERT.LISTRING` exists, or no profile does:** run both steps. When the
  profile exists, step 1 ends with `ICH10102I`, as expected.
- **Only a generic profile protects it:** skip step 1. In step 2, permit the generic profile
  instead, naming it with the `GENERIC` operand. That also gives `KAFUSER` READ on every other
  `IRR.DIGTCERT` resource the generic profile protects, so the security team decides whether that
  is acceptable.

On IBM Semeru 17/21, the JVM reads the ring as `safkeyringjce://KAFUSER/KafkaRing` with type
`JCERACFKS` (which requires no legacy protocol handler flags). Kafka's `ssl.truststore.location`
cannot take this URL: Kafka opens that setting as a file. So the ring is set as the JVM's default
trust store in `KAFKA_OPTS`
(`-Djavax.net.ssl.trustStore=safkeyringjce://KAFUSER/KafkaRing -Djavax.net.ssl.trustStoreType=JCERACFKS`,
Section 5). No `ssl.truststore.*` setting appears on any prefix, so Kafka uses that default trust.

### Step 2: Define the Started Task Profile

Bind the `KAFCONN` started task procedure to the functional RACF user ID (`KAFUSER`) and group
(`KAFGRP`):

```text
RDEFINE STARTED KAFCONN.* STDATA(USER(KAFUSER) GROUP(KAFGRP) TRUSTED(NO))
SETROPTS RACLIST(STARTED) REFRESH
```

## 5. z/OS Started Task (BPXBATCH PROC) & STDENV

To run Kafka Connect reliably as an MVS started task, adhere strictly to z/OS JCL and BPXBATCH
rules:

- **Use `PGM`, not `SH`:** Running BPXBATCH with `PARM='SH ...'` invokes a login shell that sources
  `/etc/profile` and `.profile`, silently overwriting variables set in `STDENV`. Using `PARM='PGM
  ...'` executes bash directly and preserves `STDENV`.
- **Respect the 100-Character JCL PARM= Limit & Column 71 Boundary:** Keep the resolved
  `PARM='PGM ...'` string at or under 100 characters, and keep every JCL line at or under 71
  columns (column 72 is the JCL continuation indicator).
- **STDENV Format Rules:** BPXBATCH reads `STDENV` as literal `NAME=VALUE` records—not a shell
  script. Do not include `export` keywords, `$VAR` expansions, surrounding quotes, or `#` comment
  lines.
- **OpenJ9 / Semeru JVM Flags:** Set heap sizing via `KAFKA_HEAP_OPTS` (otherwise `bin/connect-distributed`
  defaults to `-Xms256M -Xmx2G`) and garbage collection via
  `KAFKA_JVM_PERFORMANCE_OPTS=-Xgcpolicy:gencon` (OpenJ9 ignores HotSpot `-XX:+UseG1GC`
  flags).
- **UNIX Log Files:** Redirect `STDOUT` and `STDERR` to z/OS UNIX files rather than JES `SYSOUT=*` to
  prevent spool truncation and character-set corruption, and configure log4j2 to emit IBM-1047
  console output.

### 1. Wrapper Script (`/u/kafconn/confluent/start-connect.sh`)

Keep all environment variables in `connect.env` so the wrapper script never overwrites `KAFKA_OPTS`
or `LIBPATH`. Tag this script IBM-1047 and grant execute permissions (`chmod 750`):

<!-- lint: start-connect.sh -->
```bash
#!/usr/lpp/IBM/foz/v1r1/bin/bash
cd /u/kafconn/confluent/confluent-connect-8.1.0-zOS/bin || exit 1
exec ./connect-distributed ../etc/kafka/connect-distributed.properties
```

### 2. Environment File (`/u/kafconn/config/connect.env`)

Every line must be a resolved `NAME=VALUE` pair encoded in `IBM-1047`.

- **Logging:** `KAFKA_LOG4J_OPTS` points log4j2 at the IBM-1047 configuration below. Setting
  `LOG4J_CONFIGURATION_FILE` instead has no effect. `bin/connect-distributed` sets
  `-Dlog4j2.configurationFile` whenever `KAFKA_LOG4J_OPTS` is unset, and Log4j ranks that system
  property above the environment variable.
- **Trust:** `KAFKA_OPTS` makes the RACF ring the JVM's default trust store (Section 4).
- **Required by the start script:** `PATH` and `LOG_DIR`.

<!-- lint: connect.env -->
```text
JAVA_HOME=/usr/lpp/java/J17.0_64
PATH=/usr/lpp/IBM/foz/v1r1/bin:/usr/lpp/java/J17.0_64/bin:/bin:/usr/bin
KAFKA_HOME=/u/kafconn/confluent/confluent-connect-8.1.0-zOS
LIBPATH=/lib:/usr/lib:/usr/lpp/mqm/V9R4M0/java/lib
KAFKA_HEAP_OPTS=-Xms4g -Xmx4g
KAFKA_JVM_PERFORMANCE_OPTS=-server -Xgcpolicy:gencon
KAFKA_OPTS=-Djava.awt.headless=true -Djavax.net.ssl.trustStore=safkeyringjce://KAFUSER/KafkaRing -Djavax.net.ssl.trustStoreType=JCERACFKS
KAFKA_LOG4J_OPTS=-Dlog4j2.configurationFile=/u/kafconn/config/connect-log4j2.yaml
LOG_DIR=/u/kafconn/logs
_BPXK_AUTOCVT=ON
_CEE_RUNOPTS=ENVAR(JAVA_HOME=/usr/lpp/java/J17.0_64)
```

### 3. Log4j2 Configuration (`/u/kafconn/config/connect-log4j2.yaml`)

The Console appender writes `STDOUT`, which the PROC sends to `/u/kafconn/logs/connect.out`, so it
needs `charset: "IBM-1047"` to be readable on z/OS (Confluent's Connect on z/OS page). The PROC opens
that file with `OAPPEND`, and it never rotates. So the console gets `WARN` and above only, and the full
`INFO` log goes to a size-capped rolling file in `LOG_DIR`.

<!-- lint: connect-log4j2.yaml -->
```yaml
Configuration:
  Properties:
    Property:
      - name: "kafka.logs.dir"
        value: "."
      - name: "logPattern"
        value: "[%d] %p %X{connector.context}%m (%c:%L)%n"

  Appenders:
    Console:
      name: STDOUT
      PatternLayout:
        pattern: "${logPattern}"
        charset: "IBM-1047"
      ThresholdFilter:
        level: WARN

    RollingFile:
      - name: ConnectAppender
        fileName: "${sys:kafka.logs.dir}/connect.log"
        filePattern: "${sys:kafka.logs.dir}/connect-%i.log"
        PatternLayout:
          pattern: "${logPattern}"
          charset: "IBM-1047"
        SizeBasedTriggeringPolicy:
          size: "100 MB"
        DefaultRolloverStrategy:
          max: 10

  Loggers:
    Root:
      level: INFO
      AppenderRef:
        - ref: STDOUT
        - ref: ConnectAppender
```

### 4. Started Task JCL Procedure (`SYS1.PROCLIB(KAFCONN)`)

The `PARM` value fills to column 71 and resumes in column 16, the JCL rule for continuing a value in
apostrophes. `STDOUT` and `STDERR` use `PATHMODE=(SIRWXU)` and `FILEDATA=TEXT`, as on Confluent's
Connect on z/OS page, one keyword per line, within 71 columns.

<!-- lint: KAFCONN.jcl -->
```text
//KAFCONN  PROC
//CONNECT  EXEC PGM=BPXBATCH,REGION=0M,TIME=NOLIMIT,
//             PARM='PGM /usr/lpp/IBM/foz/v1r1/bin/bash /u/kafconn/conf
//             luent/start-connect.sh'
//STDENV   DD PATH='/u/kafconn/config/connect.env',PATHOPTS=(ORDONLY)
//STEPLIB  DD DSN=CSQ.SCSQAUTH,DISP=SHR
//         DD DSN=CSQ.SCSQANLE,DISP=SHR
//STDOUT   DD PATH='/u/kafconn/logs/connect.out',
//            PATHOPTS=(OWRONLY,OCREAT,OAPPEND),
//            PATHMODE=(SIRWXU),
//            FILEDATA=TEXT
//STDERR   DD PATH='/u/kafconn/logs/connect.err',
//            PATHOPTS=(OWRONLY,OCREAT,OAPPEND),
//            PATHMODE=(SIRWXU),
//            FILEDATA=TEXT
//         PEND
```

## 6. Operations & Verification

1. **Create Log Directory:** Ensure `/u/kafconn/logs` exists and is writable by `KAFUSER` before starting
   the task.
2. **Start the Task:** From the MVS console or SDSF, issue:

   ```text
   S KAFCONN
   ```

3. **Verify Health & Logs:** Check `/u/kafconn/logs/connect.out` and
   `/u/kafconn/logs/connect.err` in USS (using `cat` or `tail -f`), then query the Connect REST
   API to confirm all connectors and tasks report `RUNNING`:

   ```bash
   curl -s --cacert rest-ca.pem --cert controller.pem --key controller.key \
     https://zos-lpar.example.com:8083/connectors/my-mq-source-connector/status
   ```

4. **Graceful Shutdown:** Stop the started task cleanly via MVS console command (sends `SIGTERM` to
   the Java process):

   ```text
   P KAFCONN
   ```

## Changes from the revised PDF

Each change names the kit rule that flags the revised text, where there is one, and its evidence.
The rule IDs are from `tools/zos_lint.py`.

1. **Trust through `KAFKA_OPTS`, not `ssl.truststore.*`** (P6).
   - Removed: `ssl.truststore.type=JCERACFKS` and `ssl.truststore.location=safkeyringjce://…` on all
     four prefixes (worker, `producer.`, `consumer.`, `confluent.topic.`).
   - Added: `KAFKA_OPTS` sets `-Djavax.net.ssl.trustStore=safkeyringjce://KAFUSER/KafkaRing` and
     `-Djavax.net.ssl.trustStoreType=JCERACFKS`.
   - Rewritten: the RACF section's sentence on the ring URL. The Confluent Cloud note now says to drop
     the trust flags.
   - Evidence: Kafka 4.1 `DefaultSslEngineFactory`. A configured truststore location is opened with
     `Files.newInputStream(Paths.get(path))` (line 373). With no truststore set,
     `tmf.init(null)` uses the JVM's default trust (lines 272-273).
2. **PROC columns** (J1, J5).
   - The `PARM` value now fills to column 71 and resumes in column 16. The revised line ended in
     column 74, which cut the script path.
   - `PATHMODE=(SIRUSR,SIWUSR)` put `)` in column 72. It is now `PATHMODE=(SIRWXU)` plus
     `FILEDATA=TEXT`, one keyword per line.
   - Evidence: Confluent's Connect on z/OS page ("Configure JCL for output redirection"), and the JCL
     rule for continuing a value in apostrophes.
3. **REST API over HTTPS with client certificates** (P4 `listeners`).
   - The revised `curl` commands used HTTPS with client certificates, but its worker had no HTTPS
     listener.
   - Added: `listeners=https://0.0.0.0:8083`, `rest.advertised.listener/host.name/port`, and the full
     `listeners.https.ssl.*` set with `ssl.client.auth=required` and separate REST stores. The set
     mirrors the kit's `connect_rest_listener_ssl`.
   - Added: a note that this setup has no REST RBAC.
   - Evidence: Confluent's Connect security page, REST API TLS section. Without the
     `listeners.https.` prefix the REST listener uses the `ssl.*` settings; with it, they are
     ignored.
4. **Sink `mq.hostname=localhost`** (C4).
   - Evidence: the IBM MQ Sink configuration reference: "Either `mq.hostname` or
     `mq.connection.list` must be specified".
   - Caveat, stated in the guide: not verified on the z/OS sink 2.1.2.
5. **`confluent.license` in the worker** (P4 `confluent.license`, C5).
   - The revised guide had no license anywhere, so the connectors ran only on the trial.
   - The license and its `confluent.topic.*` block (without truststore) are now in the worker. The
     connector bodies carry neither.
   - Evidence: Confluent's license page, "Centralized License in the Kafka Connect Worker". The
     z/OS tarball is the Enterprise build: it ships `share/java/connect/kafka_2.13-8.1.0-ce.jar`.
6. **`KAFKA_LOG4J_OPTS` instead of `LOG4J_CONFIGURATION_FILE`, plus the log4j2 YAML** (E6, E9, L1).
   - Evidence: the real `bin/connect-distributed` from the 8.1.0 tarball, lines 44-56. When
     `KAFKA_LOG4J_OPTS` is unset it sets `-Dlog4j2.configurationFile=…`.
   - Evidence: Log4j's property-source priorities, where `SystemPropertiesPropertySource` (0) comes
     before `EnvironmentPropertySource` (100). The revised IBM-1047 log fix therefore never applied.
   - Added: the `connect-log4j2.yaml` block with `charset: "IBM-1047"` on the Console appender.
   - Added: `PATH` and `LOG_DIR` to `STDENV` (E9).
7. **"Replace the contents of `etc/kafka/connect-distributed.properties`"**, not edit it.
   - Evidence: the shipped file in the 8.1.0 tarball sets `confluent.topic.replication.factor=1`
     (line 82), which an in-place edit would leave behind.
8. **Link `com.ibm.mq.allclient.jar` only**, with an escape hatch for `com.ibm.mqjms.jar` and
   `com.ibm.mq.jmqi.jar` if a class is missing.
   - Evidence: the IBM MQ Source and Sink connector pages say to copy only
     `com.ibm.mq.allclient.jar`.
9. **`RDEFINE FACILITY IRR.DIGTCERT.LISTRING UACC(NONE)` before the `PERMIT`**, in its own IKJEFT1B
   step, with a pre-flight check for a generic profile (Sections 1 and 4). Evidence, all from IBM
   z/OS 3.1 documentation:
   - The `PERMIT` command reference: profile-name-1 "Specifies the name of an existing discrete or
     generic profile".
     https://www.ibm.com/docs/en/zos/3.1.0?topic=syntax-permit-maintain-resource-access-lists
   - `ICH06004I`: "profile-name NOT DEFINED TO RACF … System action: Command processing stops."
     https://www.ibm.com/docs/en/zos/3.1.0?topic=messages-ich06004i
   - `ICH10102I`: "profile-name ALREADY DEFINED TO CLASS class-name".
     https://www.ibm.com/docs/api/v1/content/SSLTBW_3.1.0/com.ibm.zos.v3r1.icha600/gk00191.htm
   - TSO/E, "Writing JCL for command execution": "If a command, program or REXX exec being
     processed by IKJEFT1B returns a non-zero return code to IKJEFT1B, IKJEFT1B saves this return
     code in register 15 and then terminates."
     https://www.ibm.com/docs/api/v1/content/SSLTBW_3.1.0/com.ibm.zos.v3r1.ikjb400/xtmpjcl.htm
10. **License-inheritance sentence corrected.**
    - The revised guide said Connect does not pass the worker's security settings to "connector
      clients or the Confluent license client".
    - The license client does inherit them; only producers and consumers need prefixes.
    - Evidence: Confluent's license page: "By default the Connect worker uses the same settings and
      the same Kafka principal for reading and writing to the `_confluent-command` license topic".
11. **At-least-once delivery note** for the 12.1.1 source, and that consumers must be idempotent.
    - Evidence: the IBM MQ Source connector overview, "delivers each message at least once by
      default"; exactly once needs `exactly.once.source.support`, `state.topic.name` and one task.
12. **z/OS certification note**: Confluent certifies V2R4 only; this guide and the kit require
    V2R5 or later.
    - Evidence: Confluent's Connect on z/OS page, "Connect on z/OS is certified with z/OS version 2,
      release 4". IBM's lifecycle page was not re-fetched for this change: it renders in JavaScript.

Format only, not a content change: the connector JSON bodies moved out of the `curl --data '…'`
arguments into their own blocks, so they can be linted. The `curl` commands read them with
`--data @file`.
