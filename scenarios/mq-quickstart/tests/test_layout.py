"""The kit must reference only paths the real Connect on z/OS 8.1.0 tarball has.

tests/fixtures/confluent-zos/layout.txt is copied from the real archive's
listing (see the README next to it). Every tarball-relative path the kit
names, in vars, build tasks, the start script and preflight, must be in it.
This catches drift between the kit and the archive Confluent ships, which the
doc page (bin/*.sh, config/, confluent-connect-zos) did not.
"""
import re
import tarfile

import yaml

from conftest import CONFLUENT_ZOS, FIXTURES, SCENARIO, TOPDIR, build_fake_archives

LAYOUT = (CONFLUENT_ZOS / "layout.txt").read_text().splitlines()
LAYOUT_TOPDIR = LAYOUT[0].rstrip("/")
PATH_CHARS = r"[A-Za-z0-9_.@-]"


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)


def _from_derived():
    derived = yaml.safe_load((SCENARIO / "vars" / "derived.yml").read_text())
    return set(derived["connect_scripts_to_convert"])


def _from_build():
    tasks = yaml.safe_load((SCENARIO / "tasks" / "build.yml").read_text())
    found = set()
    for text in _strings(tasks):
        found.update(re.findall(r"connect_tarball_topdir \}\}/(%s+(?:/%s+)*)" % (PATH_CHARS, PATH_CHARS), text))
    # The layout check loops over connect_scripts_to_convert plus quoted literals.
    layout_tasks = [t for t in tasks if "{{ connect_tarball_topdir }}/{{ item }}" in str(t.get("ansible.builtin.stat", {}))]
    assert len(layout_tasks) == 1, "expected one tarball layout check in tasks/build.yml, found %d" % len(layout_tasks)
    found.update(re.findall(r"'([^']+)'", layout_tasks[0]["loop"]))
    return found


def _from_start_script():
    text = (SCENARIO / "templates" / "start-connect.sh.j2").read_text()
    return set(re.findall(r"connect_home \}\}/(%s+(?:/%s+)*)" % (PATH_CHARS, PATH_CHARS), text))


def _from_preflight():
    text = (SCENARIO / "preflight.sh").read_text()
    block = text.split('if [[ ! -f "${CONNECT_TARBALL}" ]]; then', 1)[1].split("\nfi\n", 1)[0]
    found = set()
    for words in re.findall(r"for path in ([^;]+); do", block):
        found.update(words.split())
    found.update(re.findall(r"\$\{CONNECT_TOPDIR\}/((?:%s+/)+)" % PATH_CHARS, block))
    return found


SOURCES = {
    "vars/derived.yml": _from_derived,
    "tasks/build.yml": _from_build,
    "templates/start-connect.sh.j2": _from_start_script,
    "preflight.sh": _from_preflight,
}


def in_layout(path):
    """A file must be listed as is; a directory may be named with or without
    its trailing slash (tar lists directories with one)."""
    full = LAYOUT_TOPDIR + "/" + path
    return full in LAYOUT or (not full.endswith("/") and full + "/" in LAYOUT)


def test_every_tarball_path_the_kit_references_is_in_the_real_layout():
    per_source = {name: collect() for name, collect in SOURCES.items()}
    for name, paths in per_source.items():
        print("%s: %s" % (name, sorted(paths)))
    empty = [name for name, paths in per_source.items() if not paths]
    assert not empty, "collected no tarball paths from %s; the collector is broken" % empty
    paths = set().union(*per_source.values())
    absent = sorted("%s (%s)" % (p, name) for name, ps in per_source.items() for p in ps if not in_layout(p))
    assert not absent, "absent from layout.txt: %s" % absent
    must = {"bin/connect-distributed", "bin/kafka-run-class", "etc/kafka"}
    assert must <= {p.rstrip("/") for p in paths}, "collector missed %s" % sorted(must - {p.rstrip("/") for p in paths})


def test_top_directory_matches_the_real_archive():
    assert all(line.startswith(LAYOUT_TOPDIR + "/") for line in LAYOUT), LAYOUT
    assert LAYOUT_TOPDIR == "confluent-connect-8.1.0-zOS"
    example = yaml.safe_load((SCENARIO / "inputs.example.yml").read_text())["connect_tarball_topdir"]
    test_inputs = yaml.safe_load((FIXTURES / "inputs.test.yml").read_text())["connect_tarball_topdir"]
    assert (example, test_inputs, TOPDIR) == (LAYOUT_TOPDIR,) * 3


def test_fake_tarball_launchers_are_the_real_ones(tmp_path):
    tarball, _connector = build_fake_archives(tmp_path)
    with tarfile.open(tarball) as tar:
        launchers = {m.name: tar.extractfile(m).read() for m in tar.getmembers() if "/bin/" in m.name}
    print(sorted(launchers))
    invented = [name for name in launchers if name not in LAYOUT]
    assert not invented, "fake tarball has launchers the real one does not: %s" % invented
    assert sorted(launchers) == [TOPDIR + "/bin/connect-distributed", TOPDIR + "/bin/kafka-run-class"]
    for name, data in launchers.items():
        vendored = CONFLUENT_ZOS / name.split("/", 1)[1]
        assert data == vendored.read_bytes(), name
