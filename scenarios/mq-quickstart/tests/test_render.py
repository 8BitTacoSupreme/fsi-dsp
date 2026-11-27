"""The build play, run for real against fake archives, must produce files that
fix the guide's defects -- and must refuse to build when an input would
reintroduce one."""
import json
import re
import subprocess
import tarfile

import pytest

from conftest import PLUGIN, TOPDIR, build_fake_archives, run_build

KEYSTORE = "/u/kafconn/config/ssl/kafka-client.p12"
CLIENT_PREFIXES = ("", "producer.", "consumer.")

# Confluent Cloud run: its own credentials defined, the CP-only inputs made
# undefined, so the CC path is proven not to read them. One JSON -e because
# the values hold spaces and quotes.
CC_TARGET = json.dumps({
    "kafka_target": "cc",
    "kafka_bootstrap": "pkc-test1.us-east-1.aws.confluent.cloud:9092",
    "vault_kafka_api_key": "TESTKEY",
    "vault_kafka_api_secret": "TESTSECRET",
    "kafka_client_keystore": "{{ undefined_cp_only_input }}",
    "kafka_keystore_password": "{{ undefined_cp_only_input }}",
    "kafka_client_principal": "{{ undefined_cp_only_input }}",
    "cp_kafka_cluster_id": "{{ undefined_cp_only_input }}",
})


def read(out, rel):
    return (out / rel).read_text()


def source_connector(out):
    return json.loads(read(out, "connectors/mq-zos-source-transaction.json"))


def test_proc_runs_bash_under_pgm_within_the_parm_limit(rendered):
    jcl = read(rendered, "jcl/KAFCONN.jcl").splitlines()
    i = next(n for n, line in enumerate(jcl) if "PARM='" in line)
    parm = jcl[i].split("PARM='", 1)[1] + jcl[i + 1][15:].rstrip("'")
    assert parm == "PGM /usr/lpp/IBM/foz/v1r1/bin/bash /u/kafconn/bin/start-connect.sh"
    assert len(parm) <= 100
    assert "//STEPLIB  DD DISP=SHR,DSN=MQM.V9R4M0.SCSQAUTH" in jcl
    assert "//         DD DISP=SHR,DSN=MQM.V9R4M0.SCSQANLE" in jcl


def test_stdenv_is_literal_and_sets_kafka_opts_once(rendered):
    env = read(rendered, "rendered/connect.env")
    names = [line.split("=", 1)[0] for line in env.splitlines()]
    assert names.count("KAFKA_OPTS") == 1
    assert "$" not in env and "export" not in env and "CLASSPATH" not in names
    assert "KAFKA_OPTS=-Djavax.net.ssl.trustStore=safkeyringjce://KAFUSER/KAFCONN.RING " \
           "-Djavax.net.ssl.trustStoreType=JCERACFKS" in env.splitlines()
    assert "KAFKA_HEAP_OPTS=-Xms2g -Xmx2g" in env.splitlines()


def test_start_script_sets_nothing_and_parses(rendered):
    script = rendered / "rendered" / "start-connect.sh"
    text = script.read_text()
    assert text.startswith("#!/usr/lpp/IBM/foz/v1r1/bin/bash\n")
    assert not re.search(r"^\s*export\b", text, re.M)
    subprocess.run(["bash", "-n", str(script)], check=True)


def test_worker_uses_listeners_and_prefixed_security(rendered):
    props = read(rendered, "rendered/connect-distributed.properties").splitlines()
    assert "listeners=https://0.0.0.0:8083" in props
    assert not any(p.startswith(("rest.port", "rest.host.name")) for p in props)
    assert "bootstrap.servers=kafka-0.cp.test:9093,kafka-1.cp.test:9093" in props
    # Connect hands producers and consumers only their prefixed settings, so
    # the mTLS block has to be there three times (Kafka 4.1 Worker).
    for prefix in CLIENT_PREFIXES:
        assert prefix + "security.protocol=SSL" in props
        assert prefix + "ssl.keystore.type=PKCS12" in props
        assert prefix + "ssl.keystore.location=" + KEYSTORE in props
        assert prefix + "ssl.keystore.password=TESTKSPW" in props
        assert prefix + "ssl.endpoint.identification.algorithm=https" in props
    assert not [p for p in props if "sasl." in p]
    assert "plugin.path=/u/kafconn/plugins" in props


def test_worker_carries_the_license_and_its_mtls_client(rendered):
    # Centralized license (Confluent license page): the worker injects it into
    # each licensed connector, so PUT bodies carry neither it nor credentials.
    props = read(rendered, "rendered/connect-distributed.properties").splitlines()
    assert "confluent.license=" in props  # empty in the test inputs: an explicit trial
    assert "confluent.topic.bootstrap.servers=kafka-0.cp.test:9093,kafka-1.cp.test:9093" in props
    assert "confluent.topic.replication.factor=3" in props
    assert "confluent.topic.security.protocol=SSL" in props
    assert "confluent.topic.ssl.keystore.type=PKCS12" in props
    assert "confluent.topic.ssl.keystore.location=" + KEYSTORE in props
    assert "confluent.topic.ssl.keystore.password=TESTKSPW" in props
    assert "confluent.topic.ssl.endpoint.identification.algorithm=https" in props
    assert not [p for p in props if "sasl" in p]


def test_backslash_in_a_secret_survives_properties_parsing(tmp_path):
    # Java .properties reads "\x" as an escape, so every value is doubled.
    proc, out = run_build(tmp_path, json.dumps({"kafka_keystore_password": "pa\\ss", "confluent_license": "lic\\ense"}))
    assert proc.returncode == 0, proc.stdout[-3000:]
    props = read(out, "rendered/connect-distributed.properties").splitlines()
    for prefix in CLIENT_PREFIXES + ("confluent.topic.",):
        assert prefix + "ssl.keystore.password=pa\\\\ss" in props
    assert "confluent.license=lic\\\\ense" in props


def test_cc_target_keeps_the_api_key_path(tmp_path):
    proc, out = run_build(tmp_path, CC_TARGET)
    assert proc.returncode == 0, proc.stdout[-4000:]
    props = read(out, "rendered/connect-distributed.properties").splitlines()
    for prefix in CLIENT_PREFIXES:
        assert prefix + "security.protocol=SASL_SSL" in props
        assert prefix + "sasl.mechanism=PLAIN" in props
    assert any(p.startswith("sasl.jaas.config=") and 'username="TESTKEY"' in p for p in props)
    # No Kafka client keystore; the REST listener's own stores are listeners.https.*
    assert not [p for p in props if "ssl.keystore" in p and not p.startswith("listeners.https.")]
    # The license client authenticates with the same API key, from the worker.
    assert "confluent.topic.security.protocol=SASL_SSL" in props
    assert any(p.startswith("confluent.topic.sasl.jaas.config=") and 'password="TESTSECRET"' in p for p in props)
    config = source_connector(out)
    assert not [k for k in config if "keystore" in k]


@pytest.mark.parametrize("target", ["cp", "cc"])
def test_connector_bodies_carry_no_license_or_credentials(tmp_path, target):
    # PUT bodies are stored in the Connect configs topic, readable by anyone with
    # read on it. Sink enabled so both bodies render.
    _tar, zipfile_path = build_fake_archives(tmp_path / "sinkzip")
    extra = ["mq_sink_connector_zip=%s" % zipfile_path] + ([CC_TARGET] if target == "cc" else [])
    proc, out = run_build(tmp_path, *extra)
    assert proc.returncode == 0, proc.stdout[-3000:]
    bodies = sorted((out / "connectors").glob("*.json"))
    assert [b.name for b in bodies] == ["mq-zos-sink-settlement.json", "mq-zos-source-transaction.json"]
    for body in bodies:
        config = json.loads(body.read_text())
        leaked = [k for k in config if k == "confluent.license" or k.startswith("confluent.topic.")
                  or k.endswith(".password") or k.endswith("sasl.jaas.config")]
        assert not leaked, "%s carries %s" % (body.name, leaked)
        assert all(isinstance(v, str) for v in config.values()), body.name


RBAC_BINDINGS = [
    "bind ResourceOwner Group:zos-connect-kafconn",
    "bind ResourceOwner Topic:zos-connect-kafconn-configs",
    "bind ResourceOwner Topic:zos-connect-kafconn-offsets",
    "bind ResourceOwner Topic:zos-connect-kafconn-status",
    "bind DeveloperRead Topic:_confluent-command",
    "bind DeveloperWrite Topic:_confluent-command",
    "bind DeveloperWrite Topic:payments.mq-bridge.v1.transaction",
]
SINK_RBAC = [
    "bind DeveloperRead Topic:payments.mq-bridge.v1.settlement",
    "bind DeveloperRead Group:connect-mq-zos-sink-settlement",
]


def script_lines(path):
    subprocess.run(["bash", "-n", str(path)], check=True)
    return path.read_text().splitlines()


def test_cp_kafka_access_script_is_gated_rbac(rendered):
    lines = script_lines(rendered / "kafka" / "kafka-access.sh")
    assert lines[0] == "#!/usr/bin/env bash"
    assert "# GATED: for the Kafka platform team. This kit never runs it." in lines
    assert "set -euo pipefail" in lines
    assert "PRINCIPAL=User:kafconn" in lines and "KAFKA_CLUSTER_ID=TestKafkaCluster0" in lines
    assert any(line.startswith(': "${MDS_URL:?') for line in lines)
    for binding in RBAC_BINDINGS:
        assert binding in lines, binding
    assert not [line for line in lines if line.startswith("bind ") and line not in RBAC_BINDINGS]
    assert not [line for line in lines if "kafka-acls" in line]


def test_cp_kafka_access_script_covers_the_sink(tmp_path):
    _tar, zipfile_path = build_fake_archives(tmp_path / "sinkzip")
    proc, out = run_build(tmp_path, "mq_sink_connector_zip=%s" % zipfile_path)
    assert proc.returncode == 0, proc.stdout[-3000:]
    lines = script_lines(out / "kafka" / "kafka-access.sh")
    for binding in RBAC_BINDINGS + SINK_RBAC:
        assert binding in lines, binding


def test_cp_kafka_access_script_in_acl_mode(tmp_path):
    proc, out = run_build(tmp_path, "cp_authorizer=acls")
    assert proc.returncode == 0, proc.stdout[-3000:]
    lines = script_lines(out / "kafka" / "kafka-access.sh")
    expected = [
        "acl --operation Read --group zos-connect-kafconn",
        "acl --operation Create --operation Read --operation Write --topic zos-connect-kafconn-configs",
        "acl --operation Create --operation Read --operation Write --topic zos-connect-kafconn-offsets",
        "acl --operation Create --operation Read --operation Write --topic zos-connect-kafconn-status",
        "acl --operation Describe --operation Read --operation Write --topic _confluent-command",
        "acl --operation Write --topic payments.mq-bridge.v1.transaction",
    ]
    for acl in expected:
        assert acl in lines, acl
    assert any(line.startswith(': "${ADMIN_CONFIG:?') for line in lines)
    assert not [line for line in lines if "confluent iam" in line or line.startswith("bind ")]


def test_cc_target_renders_no_kafka_access_and_clears_a_stale_one(tmp_path):
    proc, out = run_build(tmp_path)
    assert proc.returncode == 0, proc.stdout[-3000:]
    assert (out / "kafka" / "kafka-access.sh").is_file()
    proc, out = run_build(tmp_path, CC_TARGET)
    assert proc.returncode == 0, proc.stdout[-3000:]
    assert not (out / "kafka").exists()


@pytest.mark.parametrize("placement,network", [
    ("same_cec", "SYSPROG   network path inside this CEC (HiperSockets or SMC-D) from the LPAR to "
                 "kafka-0.cp.test:9093,kafka-1.cp.test:9093 (preflight tested it)"),
    ("linuxone", "NETWORK   path to the adjacent LinuxONE (SMC-R over RoCE Express, or OSA) from the LPAR to "
                 "kafka-0.cp.test:9093,kafka-1.cp.test:9093 (preflight tested it)"),
    ("distributed", "NETWORK   routed path and firewall rules from the LPAR to "
                    "kafka-0.cp.test:9093,kafka-1.cp.test:9093 (preflight tested it)"),
])
def test_gates_name_the_network_path_for_the_placement(tmp_path, placement, network):
    proc, out = run_build(tmp_path, "cp_placement=" + placement)
    assert proc.returncode == 0, proc.stdout[-3000:]
    gates = read(out, "gates.txt").splitlines()
    assert network in gates
    assert [g for g in gates if g.startswith(("NETWORK", "SYSPROG   network"))] == [
        network, "NETWORK   inbound TCP 8083 to zos-test.example.com from this controller"]
    kafka = [g for g in gates if g.startswith("KAFKA")]
    assert kafka == ["KAFKA     review + apply %s/kafka/kafka-access.sh: rbac for User:kafconn" % out]


def test_cc_gates_keep_the_outbound_ticket_only(tmp_path):
    proc, out = run_build(tmp_path, CC_TARGET)
    assert proc.returncode == 0, proc.stdout[-3000:]
    gates = read(out, "gates.txt").splitlines()
    assert "NETWORK   outbound pkc-test1.us-east-1.aws.confluent.cloud:9092 from the LPAR (preflight tested it)" in gates
    assert not [g for g in gates if g.startswith("KAFKA") or "HiperSockets" in g]


def test_cp_with_jvm_default_trust_gets_a_cacerts_gate(tmp_path):
    proc, out = run_build(tmp_path, "tls_truststore=jvm_default")
    assert proc.returncode == 0, proc.stdout[-3000:]
    gates = read(out, "gates.txt").splitlines()
    assert ("SYSPROG   add the CA that signs the brokers to /usr/lpp/java/J17.0_64/lib/security/cacerts "
            "(tls_truststore: jvm_default)") in gates
    assert not [g for g in gates if "RACFRING" in g]


@pytest.mark.parametrize("bad", ["kafka_target=onprem", "cp_placement=mainframe", "cp_authorizer=ldap"])
def test_unknown_target_choice_stops_the_build(tmp_path, bad):
    proc, _out = run_build(tmp_path, bad)
    assert proc.returncode != 0
    assert bad.split("=")[0] in proc.stdout


def test_cp_default_refuses_a_confluent_cloud_bootstrap(tmp_path):
    # An inputs.yml from before the CP target has no kafka_target and a CC
    # bootstrap: say what to set instead of failing on a missing keystore.
    proc, _out = run_build(tmp_path, "kafka_bootstrap=pkc-old.us-east-1.aws.confluent.cloud:9092")
    assert proc.returncode != 0
    assert "set kafka_target: cc" in proc.stdout


def test_missing_keystore_stops_the_build(tmp_path):
    proc, _out = run_build(tmp_path, "kafka_client_keystore=%s" % (tmp_path / "absent.p12"))
    assert proc.returncode != 0
    assert "kafka_client_keystore" in proc.stdout and "absent.p12" in proc.stdout


@pytest.mark.parametrize("placeholder", [
    "kafka_client_principal=User:<PLACEHOLDER_CN>",
    "cp_kafka_cluster_id=<PLACEHOLDER_CLUSTER_ID>",
    "racf_ca_label=<PLACEHOLDER_CA_LABEL>",
])
def test_cp_placeholders_stop_the_build(tmp_path, placeholder):
    proc, _out = run_build(tmp_path, placeholder)
    assert proc.returncode != 0
    assert "still has a placeholder: " + placeholder.split("=", 1)[1] in proc.stdout


def test_bundle_keeps_exec_bits_shebangs_and_binary_jars(rendered, tmp_path):
    src_tar, src_zip = build_fake_archives(tmp_path / "ref")
    with tarfile.open(src_tar) as t:
        original_jar = t.extractfile(TOPDIR + "/share/java/kafka/kafka-clients.jar").read()
    raw = (rendered / "connect-zos-bundle.tar").read_bytes()
    assert raw[257:265] == b"ustar\x0000", "first header is not POSIX ustar: %r" % raw[257:265]
    with tarfile.open(rendered / "connect-zos-bundle.tar") as bundle:
        assert not any(m.pax_headers for m in bundle.getmembers()), "bundle carries pax headers"
        for script in ("bin/connect-distributed", "bin/kafka-run-class"):
            member = bundle.getmember(TOPDIR + "/" + script)
            assert member.mode & 0o111, "%s lost its exec bits: %o" % (script, member.mode)
            assert bundle.extractfile(member).readline() == b"#!/usr/lpp/IBM/foz/v1r1/bin/bash\n"
        assert bundle.extractfile(TOPDIR + "/share/java/kafka/kafka-clients.jar").read() == original_jar
        assert bundle.getmember("plugins/" + PLUGIN + "/lib/kafka-connect-ibmmq-zos.jar").isfile()


def jcl_steps(jcl):
    """(EXEC line, SYSTSIN lines) for each step of a job."""
    steps, instream = [], False
    for line in jcl:
        if instream:
            if line.startswith(("/*", "//")):
                instream = False
            else:
                steps[-1][1].append(line)
                continue
        if line.startswith("//") and not line.startswith("//*") and " EXEC " in line:
            steps.append((line, []))
        elif re.search(r"\bDD\s+\*", line):
            instream = True
    return steps


def test_racfring_defines_the_listring_profile_in_its_own_step(rendered, zos_lint):
    # PERMIT needs an existing profile (IBM: ICH06004I NOT DEFINED TO RACF,
    # command processing stops), and IKJEFT1B ends the step at the first
    # non-zero RC, so an already-defined profile must not share the PERMIT's step.
    steps = jcl_steps(read(rendered, "jcl/RACFRING.jcl").splitlines())
    assert [s[0].split()[1:3] for s in steps] == [["EXEC", "PGM=IKJEFT1B"]] * 2, [s[0] for s in steps]
    commands = [[cmd for _n, cmd in zos_lint._tso_commands(list(enumerate(sysin, 1)))] for _exec, sysin in steps]
    assert commands[0] == ["RDEFINE FACILITY IRR.DIGTCERT.LISTRING UACC(NONE)"]
    assert [c for c in commands[1] if c.startswith("PERMIT IRR.DIGTCERT.LISTRING ")], commands[1]
    assert "COND=" not in steps[1][0]
    gates = read(rendered, "gates.txt").splitlines()
    # The security team works from gates.txt, so the generic-profile check is on
    # the ticket line, not only in the README and the job comments. It names both
    # halves of the fix: with DEFPROF gone, a PERMIT of the discrete name fails
    # (ICH06004I) and ends the step before the RACLIST refreshes.
    assert ("SECURITY  review + submit KAFUSER.KAFCONN.CNTL(RACFRING): key ring KAFCONN.RING + "
            "IRR.DIGTCERT.LISTRING READ (profile defined if absent; if only a generic profile "
            "covers it today, delete step DEFPROF and change the PERMIT to name that generic "
            "profile, with GENERIC; see the job comments)") in gates, gates


def test_jvm_default_truststore_drops_keyring(tmp_path):
    proc, out = run_build(tmp_path, "tls_truststore=jvm_default")
    assert proc.returncode == 0, proc.stdout[-3000:]
    assert not (out / "jcl" / "RACFRING.jcl").exists()
    assert "KAFKA_OPTS" not in read(out, "rendered/connect.env")


def test_sink_is_built_when_its_zip_is_given(tmp_path):
    _tar, zipfile_path = build_fake_archives(tmp_path / "sinkzip")
    proc, out = run_build(tmp_path, "mq_sink_connector_zip=%s" % zipfile_path)
    assert proc.returncode == 0, proc.stdout[-3000:]
    sink = read(out, "connectors/mq-zos-sink-settlement.json")
    assert '"connector.class": "io.confluent.connect.jms.IbmMqSinkConnector"' in sink
    assert '"topics": "payments.mq-bridge.v1.settlement"' in sink


def test_placeholder_input_stops_the_build(tmp_path):
    proc, _out = run_build(tmp_path, "mq_queue_manager=<PLACEHOLDER_QMGR>")
    assert proc.returncode != 0
    assert "still has a placeholder: <PLACEHOLDER_QMGR>" in proc.stdout


def test_long_install_path_fails_the_parm_gate(tmp_path):
    proc, _out = run_build(tmp_path, "connect_base_dir=/u/" + "x" * 60)
    assert proc.returncode != 0
    assert re.search(r"J4 .*KAFCONN\.jcl.*PARM= value longer than 100 characters", proc.stdout)
