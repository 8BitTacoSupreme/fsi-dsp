"""The corrected guide's code blocks must pass the kit's own linter.

reference/connect-on-z-quickstart-corrected.md marks each block a reader copies
to z/OS with <!-- lint: NAME --> on the line before its fence. Every marked
block is written out as NAME and linted; the set of names is pinned, so a block
that loses its marker (and with it, its lint) fails here instead of going
unchecked.
"""
import hashlib
import re

from conftest import SCENARIO

GUIDE = SCENARIO / "reference" / "connect-on-z-quickstart-corrected.md"
PDF = SCENARIO / "reference" / "connect-on-z-quickstart-revised-2026-11.pdf"
EXPECTED = {
    "connect-distributed.properties", "connect.env", "start-connect.sh", "KAFCONN.jcl",
    "racdcert.tso", "mq-source-connector.json", "mq-sink-connector.json", "connect-log4j2.yaml",
}
MARKER = re.compile(r"<!-- lint: (\S+) -->")
BLOCK = re.compile(r"^<!-- lint: (\S+) -->\n```[A-Za-z0-9_+-]*\n(.*?)\n```$", re.M | re.S)


def extract(dest):
    text = GUIDE.read_text(encoding="utf-8")
    markers = MARKER.findall(text)
    blocks = BLOCK.findall(text)
    assert [name for name, _body in blocks] == markers, "a marker is not directly followed by a fenced block"
    names = [name for name, _body in blocks]
    assert len(names) == len(set(names)), "duplicate lint names: %s" % names
    for name, body in blocks:
        (dest / name).write_text(body + "\n", encoding="utf-8")
    return set(names)


def test_every_marked_block_is_extracted(tmp_path):
    assert extract(tmp_path) == EXPECTED


def test_corrected_guide_lints_clean(zos_lint, tmp_path):
    names = extract(tmp_path)
    checked, findings = zos_lint.lint_paths([str(tmp_path)])
    print("extracted %d, checked %d, findings %d" % (len(names), checked, len(findings)))
    assert checked == len(EXPECTED) > 0
    assert findings == [], "\n".join(str(f) for f in findings)


def test_header_records_the_source_pdf_sha256():
    recorded = re.search(r"sha256 `([0-9a-f]{64})`", GUIDE.read_text(encoding="utf-8"))
    assert recorded, "no sha256 in the guide header"
    assert recorded.group(1) == hashlib.sha256(PDF.read_bytes()).hexdigest()


def test_listring_profile_is_defined_in_its_own_step():
    # IKJEFT1B ends a step at the first non-zero command RC, and RDEFINE of a
    # profile that already exists ends non-zero (ICH10102I). An RDEFINE among the
    # racdcert.tso commands would skip the PERMIT and the refreshes after it.
    text = GUIDE.read_text(encoding="utf-8")
    tso = dict(BLOCK.findall(text))["racdcert.tso"]
    assert "PERMIT IRR.DIGTCERT.LISTRING " in tso
    assert "RDEFINE" not in tso, tso
    own = re.search(r"^```text\nRDEFINE FACILITY IRR\.DIGTCERT\.LISTRING UACC\(NONE\)\n```$", text, re.M)
    assert own, "no block that holds only the LISTRING RDEFINE"
    assert own.start() < text.index("<!-- lint: racdcert.tso -->"), "the RDEFINE step must come first"
