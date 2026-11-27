"""zos_lint must reject each defect where the guide (or upstream Kafka, or
Confluent's z/OS build) ships it, and accept what the playbook renders.

The guide fixtures are verbatim excerpts of reference/connect-on-z-quickstart-2025-08.pdf;
the guide-revised fixtures are verbatim excerpts of the revised guide,
reference/connect-on-z-quickstart-revised-2026-11.pdf, whose finding set is
pinned exactly; the upstream fixtures are apache/kafka 4.1 files; the
confluent-zos fixtures are the real launchers from Confluent's Connect on z/OS
8.1.0 tarball.
"""
import json

import pytest

from conftest import CONFLUENT_ZOS, FIXTURES, TOPDIR

GUIDE = FIXTURES / "guide"
GUIDE_REVISED = FIXTURES / "guide-revised"
UPSTREAM = FIXTURES / "upstream"


def rules_for(zos_lint, path):
    checked, findings = zos_lint.lint_paths([str(path)])
    assert checked == 1, "linter did not examine %s" % path
    return {f.rule for f in findings}


# (fixture, rules that must fire) -- each rule tied to a defect in the guide
GUIDE_DEFECTS = [
    ("connect-distributed.properties", {"P1", "P3", "P4"}),  # inline comments; rest.port; no listeners
    ("mq-source.properties", {"P1"}),                        # tasks.max=1 # Adjust as needed
    ("connect.env", {"E1", "E2", "E3", "E6", "E7", "E9", "E10"}),  # export/$/quotes/CLASSPATH/G1/heap
    ("start-connect.sh", {"S1"}),                            # KAFKA_OPTS set outside STDENV
    ("KAFCONN.jcl", {"J1", "J3", "J4", "J6"}),               # >71 cols; JUSER/MQHOME; 165-char PARM; SH
    ("racdcert.tso", {"J7"}),                                # ADD('label') DSN(...)
    ("mq-source-connector.json", {"C1"}),                    # {"name","config"} wrapper
]


@pytest.mark.parametrize("name,expected", GUIDE_DEFECTS, ids=[n for n, _ in GUIDE_DEFECTS])
def test_rule_fires_on_guide_excerpt(zos_lint, name, expected):
    fired = rules_for(zos_lint, GUIDE / name)
    assert expected <= fired, "missing %s; fired %s" % (sorted(expected - fired), sorted(fired))


def test_guide_parm_is_165_characters(zos_lint):
    _checked, findings = zos_lint.lint_paths([str(GUIDE / "KAFCONN.jcl")])
    j4 = [f for f in findings if f.rule == "J4"]
    assert len(j4) == 1 and "165 characters" in j4[0].detail


def test_guide_orphan_symbolics_are_named(zos_lint):
    _checked, findings = zos_lint.lint_paths([str(GUIDE / "KAFCONN.jcl")])
    assert sorted(f.detail for f in findings if f.rule == "J3") == ["JUSER", "MQHOME"]


# --- The revised guide (2026-11): the exact rule set per file, no more, no fewer.
GUIDE_REVISED_RULES = [
    ("connect-distributed.properties", {"P4", "P6"}),
    ("connect.env", {"E6", "E9"}),
    ("KAFCONN.jcl", {"J1", "J5"}),
    ("mq-sink-connector.json", {"C4"}),
    ("mq-source-connector.json", set()),
    ("racdcert.tso", set()),
    ("start-connect.sh", set()),
]


def revised(zos_lint, name):
    checked, findings = zos_lint.lint_paths([str(GUIDE_REVISED / name)])
    assert checked == 1, "linter did not examine %s" % name
    return findings


@pytest.mark.parametrize("name,expected", GUIDE_REVISED_RULES, ids=[n for n, _ in GUIDE_REVISED_RULES])
def test_revised_guide_fires_exactly_the_expected_rules(zos_lint, name, expected):
    fired = {f.rule for f in revised(zos_lint, name)}
    assert fired == expected, "fired %s, expected %s" % (sorted(fired), sorted(expected))


def test_revised_guide_has_15_findings_over_7_files(zos_lint):
    checked, findings = zos_lint.lint_paths([str(GUIDE_REVISED)])
    assert (checked, len(findings)) == (7, 15), "\n".join(str(f) for f in findings)


# One test per defect in the revised guide.
def test_revised_defect_1_safkeyring_truststore_location(zos_lint):
    # Kafka opens ssl.truststore.location as a file (DefaultSslEngineFactory).
    p6 = [f for f in revised(zos_lint, "connect-distributed.properties") if f.rule == "P6"]
    assert sorted(f.detail.split("=", 1)[0] for f in p6) == sorted(
        prefix + "ssl.truststore.location" for prefix in ("", "producer.", "consumer.", "confluent.topic."))
    assert all("safkeyringjce://KAFUSER/KafkaRing" in f.detail for f in p6)


def test_revised_defect_2_proc_breaks_column_71(zos_lint):
    findings = revised(zos_lint, "KAFCONN.jcl")
    assert sorted(f.line for f in findings if f.rule == "J1") == [3, 9, 11]
    assert [f.line for f in findings if f.rule == "J5"] == [3]
    assert [f.detail for f in findings if f.rule == "J1"] == ["74 columns", "72 columns", "72 columns"]


def test_revised_defect_3_no_rest_listener(zos_lint):
    p4 = [f.detail for f in revised(zos_lint, "connect-distributed.properties") if f.rule == "P4"]
    assert "listeners" in p4


def test_revised_defect_4_sink_has_no_mq_hostname(zos_lint):
    c4 = [f.detail for f in revised(zos_lint, "mq-sink-connector.json") if f.rule == "C4"]
    assert len(c4) == 1 and "mq.hostname" in c4[0] and "mq.connection.list" in c4[0], c4


def test_revised_defect_5_no_license_in_the_worker(zos_lint):
    p4 = [f.detail for f in revised(zos_lint, "connect-distributed.properties") if f.rule == "P4"]
    assert sorted(p4) == ["confluent.license", "listeners"]


def test_revised_defect_6_log4j_configuration_file_is_outranked(zos_lint):
    e6 = [f for f in revised(zos_lint, "connect.env") if f.rule == "E6"]
    assert [f.line for f in e6] == [7]
    detail = e6[0].detail
    assert detail.startswith("LOG4J_CONFIGURATION_FILE")
    assert "KAFKA_LOG4J_OPTS" in detail and "-Dlog4j2.configurationFile" in detail, detail


SINK_BINDINGS = {
    "connector.class": "io.confluent.connect.jms.IbmMqSinkConnector", "topics": "t", "mq.queue.manager": "QM01",
    "mq.transport.type": "bindings", "jms.destination.name": "Q",
}


@pytest.mark.parametrize("extra,c4", [
    ({}, ["mq.hostname or mq.connection.list"]),
    ({"mq.connection.list": "localhost:1414"}, []),
    ({"mq.hostname": "localhost"}, []),
], ids=["neither", "connection-list", "hostname"])
def test_sink_needs_mq_hostname_or_connection_list(zos_lint, tmp_path, extra, c4):
    path = tmp_path / "sink.json"
    path.write_text(json.dumps(dict(SINK_BINDINGS, **extra)))
    checked, findings = zos_lint.lint_paths([str(path)])
    assert checked == 1
    assert [f.detail.split(" (", 1)[0] for f in findings if f.rule == "C4"] == c4, [str(f) for f in findings]


@pytest.mark.parametrize("name,rule", [
    ("kafka-run-class.sh", "S2"),       # #!/bin/bash does not exist on z/OS
    ("connect-distributed.sh", "S2"),
    ("connect-log4j2.yaml", "L1"),      # Console appender without charset IBM-1047
])
def test_rule_fires_on_upstream_file(zos_lint, name, rule):
    assert rule in rules_for(zos_lint, UPSTREAM / name)


# The real launchers have no .sh suffix. rules_for() asserts the file was
# examined, so this also proves kind_of() lints extensionless launchers.
@pytest.mark.parametrize("script", ["bin/connect-distributed", "bin/kafka-run-class"])
def test_s2_fires_on_confluent_zos_launcher(zos_lint, script):
    assert (CONFLUENT_ZOS / script).read_text().startswith("#!/bin/bash\n")
    assert "S2" in rules_for(zos_lint, CONFLUENT_ZOS / script)


# Rules for IBM/Kafka constraints the guide happens not to violate: synthetic known-bad input.
SYNTHETIC = [
    ("p2.properties", "listeners=http://0.0.0.0:8083 \n", "P2"),
    ("p5.properties", "group.id=a\ngroup.id=b\n", "P5"),
    ("e4.env", "JAVA_HOME=/usr/lpp/java/J17.0_64 \n", "E4"),
    ("e5.env", "LOG_DIR=/a\nLOG_DIR=/b\n", "E5"),
    ("e8.env", "KAFKA_OPTS=-Xifa:off\n", "E8"),
    ("e9.env", "KAFKA_JVM_PERFORMANCE_OPTS=-Djava.awt.headless=true\n", "E9"),
    ("s2.sh", "#!/usr/bin/env bash\necho hi\n", "S2"),
    ("j2.jcl", "//STEP1   EXEC PGM=IEFBR14\nSTRAY TEXT\n", "J2"),
    ("j5.jcl", "//STDOUT   DD PATH='/u/kafconn/lo\n//             gs/x.out'\n", "J5"),
    ("j8.jcl", "//TOOLONGNAME EXEC PGM=IEFBR14\n", "J8"),
    ("c2.json", '{"connector.class": "io.confluent.connect.ibm.mq.IbmMQSourceConnector", "tasks.max": 1}', "C2"),
    ("c3.json", '{"connector.class": "io.confluent.connect.ibm.mq.IbmMQSourceConnector", "mq.transport.type": "client"}', "C3"),
    ("c4.json", '{"connector.class": "io.confluent.connect.ibm.mq.IbmMQSourceConnector", "mq.transport.type": "bindings"}', "C4"),
    ("p6.properties", "listeners.https.ssl.keystore.location=safkeyringjce://U/R\n", "P6"),
    ("c5-license.json", '{"connector.class": "io.confluent.connect.ibm.mq.IbmMQSourceConnector", "confluent.license": ""}', "C5"),
    ("c5-password.json", '{"connector.class": "io.confluent.connect.ibm.mq.IbmMQSourceConnector", '
                         '"confluent.topic.ssl.keystore.password": "x"}', "C5"),
    ("c5-jaas.json", '{"connector.class": "io.confluent.connect.ibm.mq.IbmMQSourceConnector", '
                     '"confluent.topic.sasl.jaas.config": "x"}', "C5"),
]


@pytest.mark.parametrize("name,text,rule", SYNTHETIC, ids=[r for _, _, r in SYNTHETIC])
def test_rule_fires_on_synthetic_bad_input(zos_lint, tmp_path, name, text, rule):
    path = tmp_path / name
    path.write_text(text)
    assert rule in rules_for(zos_lint, path)


def test_rendered_output_is_clean(zos_lint, rendered):
    checked, findings = zos_lint.lint_paths([
        str(rendered / "rendered"), str(rendered / "jcl"), str(rendered / "connectors"),
        str(rendered / "build" / TOPDIR / "bin"),
    ])
    assert checked == 11, "expected 4 rendered + 4 JCL + 1 connector + 2 launcher scripts, got %d" % checked
    assert findings == [], "\n".join(str(f) for f in findings)


def test_nothing_checked_is_not_a_pass(zos_lint, tmp_path, capsys):
    (tmp_path / "README.txt").write_text("not a lintable file\n")
    assert zos_lint.main([str(tmp_path)]) == 2
    assert "0 file(s) checked" in capsys.readouterr().out
