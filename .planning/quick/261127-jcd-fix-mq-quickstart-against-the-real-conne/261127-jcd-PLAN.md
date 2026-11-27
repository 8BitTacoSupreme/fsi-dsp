---
phase: quick-261127-jcd
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  # Task 1 (workstream A)
  - scenarios/mq-quickstart/vars/derived.yml
  - scenarios/mq-quickstart/preflight.sh
  - scenarios/mq-quickstart/tasks/build.yml
  - scenarios/mq-quickstart/tasks/install.yml
  - scenarios/mq-quickstart/templates/start-connect.sh.j2
  - scenarios/mq-quickstart/templates/connect.env.j2
  - scenarios/mq-quickstart/inputs.example.yml
  - scenarios/mq-quickstart/tools/zos_lint.py
  - scenarios/mq-quickstart/tests/conftest.py
  - scenarios/mq-quickstart/tests/test_preflight.py
  - scenarios/mq-quickstart/tests/test_render.py
  - scenarios/mq-quickstart/tests/test_lint.py
  - scenarios/mq-quickstart/tests/test_layout.py
  - scenarios/mq-quickstart/tests/fixtures/inputs.test.yml
  - scenarios/mq-quickstart/tests/fixtures/confluent-zos/bin/connect-distributed
  - scenarios/mq-quickstart/tests/fixtures/confluent-zos/bin/kafka-run-class
  - scenarios/mq-quickstart/tests/fixtures/confluent-zos/layout.txt
  - scenarios/mq-quickstart/tests/fixtures/confluent-zos/README.md
  # Task 2 (workstreams B + C)
  - scenarios/mq-quickstart/templates/connect-distributed.properties.j2
  - scenarios/mq-quickstart/vars/connectors.yml
  - scenarios/mq-quickstart/tests/test_rest_api.py
  - scenarios/mq-quickstart/tests/fixtures/guide-revised/connect-distributed.properties
  - scenarios/mq-quickstart/tests/fixtures/guide-revised/connect.env
  - scenarios/mq-quickstart/tests/fixtures/guide-revised/start-connect.sh
  - scenarios/mq-quickstart/tests/fixtures/guide-revised/KAFCONN.jcl
  - scenarios/mq-quickstart/tests/fixtures/guide-revised/racdcert.tso
  - scenarios/mq-quickstart/tests/fixtures/guide-revised/mq-source-connector.json
  - scenarios/mq-quickstart/tests/fixtures/guide-revised/mq-sink-connector.json
  - scenarios/mq-quickstart/tests/fixtures/guide-revised/README.md
  # Task 3 (workstreams D + E + F)
  - scenarios/mq-quickstart/templates/gated/RACFRING.jcl.j2
  - scenarios/mq-quickstart/README.md
  - scenarios/mq-quickstart/reference/connect-on-z-quickstart-revised-2026-11.pdf
  - scenarios/mq-quickstart/reference/connect-on-z-quickstart-corrected.md
  - scenarios/mq-quickstart/tests/test_guide.py
autonomous: true
requirements: [WS-A, WS-B, WS-C, WS-D, WS-E, WS-F, VER-1, VER-2, VER-3, VER-4, VER-5, VER-6]

must_haves:
  truths:
    - "preflight's controller tarball check and `--tags build --skip-tags preflight` both PASS against the real 802 MB confluent-connect-8.1.0-zOS.tar.gz (sha256 b45874cb96dabb88cff66007cd61f2d0776c48f673118eabfeb4e381e8fca330); the bundle is ustar, carries every one of the archive's 1,610 entries, and both bin/connect-distributed and bin/kafka-run-class are mode 755 with #!/usr/lpp/IBM/foz/v1r1/bin/bash"
    - "The test suite builds its fake tarball with the real layout (confluent-connect-8.1.0-zOS/bin/{connect-distributed,kafka-run-class}, etc/kafka/) from Confluent's real launch scripts, and an Apache-layout tarball (bin/*.sh, config/) FAILS preflight naming the missing real paths"
    - "Every tarball path the kit references (vars, build tasks, start script, preflight) exists in tests/fixtures/confluent-zos/layout.txt, which is copied verbatim from the real listing"
    - "The rendered worker properties carry confluent.license, confluent.topic.bootstrap.servers, confluent.topic.replication.factor=3 and the full confluent.topic. client-security block; no connector PUT body (cp or cc, source or sink) carries confluent.license, confluent.topic.*, any *.password or sasl.jaas.config"
    - "zos_lint on the 7 verbatim revised-guide excerpts reports exactly the expected rule set per file (P4x2, P6x4, E6, E9x3, J1x3, J5, C4x1 = 15 findings), each revised-guide defect has its own test, and the kit's own rendered output is still clean (11 files, 0 findings)"
    - "RACFRING defines FACILITY IRR.DIGTCERT.LISTRING in its own first IKJEFT1B step before the PERMIT step, ONLY IF IBM documentation confirms PERMIT fails on an undefined profile; otherwise RACFRING is unchanged and the report says 'not confirmed, no change' with the sources tried"
    - "reference/connect-on-z-quickstart-corrected.md lint-tests clean: every <!-- lint: --> block is extracted (exact expected name set), zos_lint checks that many files (>0) and reports 0 findings"
    - "Every new or changed test was mutation-checked in a scratch copy: each mutant turns the suite red in the intended test (pytest rc 1, not a collection error), the no-op control stays green with the same collected count, and the sha256 of every file under scenarios/mq-quickstart is unchanged afterwards"
  artifacts:
    - path: "scenarios/mq-quickstart/tests/fixtures/confluent-zos/layout.txt"
      provides: "Paths the kit depends on, copied from the real 8.1.0 tarball listing"
      contains: "confluent-connect-8.1.0-zOS/bin/kafka-run-class"
    - path: "scenarios/mq-quickstart/tests/fixtures/confluent-zos/README.md"
      provides: "Provenance: tarball URL, Last-Modified 2026-11-09, tarball sha256, per-file sha256, Apache-2.0"
      contains: "b45874cb96dabb88cff66007cd61f2d0776c48f673118eabfeb4e381e8fca330"
    - path: "scenarios/mq-quickstart/tests/test_layout.py"
      provides: "Kit-vs-real-archive drift test"
    - path: "scenarios/mq-quickstart/tools/zos_lint.py"
      provides: "P6, C5 rules; P4 license; C4 sink hostname; per-variable E6 reasons; extensionless launchers linted"
      contains: "\"P6\""
    - path: "scenarios/mq-quickstart/tests/fixtures/guide-revised/KAFCONN.jcl"
      provides: "Verbatim revised-guide PROC with exact PDF columns"
    - path: "scenarios/mq-quickstart/templates/connect-distributed.properties.j2"
      provides: "Centralized license + confluent.topic. block in the worker"
      contains: "confluent.license="
    - path: "scenarios/mq-quickstart/reference/connect-on-z-quickstart-corrected.md"
      provides: "Corrected guide, lint-tested, with 'Changes from the revised PDF'"
      contains: "<!-- lint: KAFCONN.jcl -->"
    - path: "scenarios/mq-quickstart/reference/connect-on-z-quickstart-revised-2026-11.pdf"
      provides: "The revised PDF, byte-identical to ~/Downloads copy"
    - path: "scenarios/mq-quickstart/tests/test_guide.py"
      provides: "Extract marked blocks, assert exact set, lint 0 findings"
  key_links:
    - from: "scenarios/mq-quickstart/tasks/build.yml (Lint everything z/OS will read)"
      to: "tools/zos_lint.py kind_of()"
      via: "explicit argv paths .../bin/connect-distributed and .../bin/kafka-run-class (no .sh suffix)"
      pattern: "connect-distributed\"|kafka-run-class\""
    - from: "scenarios/mq-quickstart/vars/connectors.yml"
      to: "PUT /connectors/{name}/config body"
      via: "mq_source_config / mq_sink_config with no combine(confluent_topic_security)"
      pattern: "config: \"\\{\\{ mq_(source|sink)_config \\}\\}\""
    - from: "scenarios/mq-quickstart/templates/connect-distributed.properties.j2"
      to: "kafka_client_security"
      via: "props_block(kafka_client_security, 'confluent.topic.')"
      pattern: "props_block\\(kafka_client_security, 'confluent\\.topic\\.'\\)"
    - from: "scenarios/mq-quickstart/tests/test_guide.py"
      to: "reference/connect-on-z-quickstart-corrected.md"
      via: "<!-- lint: <filename> --> marker immediately before a fenced block"
      pattern: "<!-- lint: "
---

<objective>
Make scenarios/mq-quickstart work against the REAL Confluent Connect on z/OS 8.1.0 tarball, move the
connector license to the worker, add a lint rule for every defect in the revised (2026-11) quickstart
guide, define the RACF LISTRING profile if IBM confirms it is required, correct the README, and commit
the revised PDF plus a corrected, lint-tested Markdown guide.

Purpose: The kit is blocked today: preflight and build both fail on the real archive (no `*.sh`, no
`config/`, top dir `confluent-connect-8.1.0-zOS`), and the tests stayed green only because their fake
archive copied Confluent's doc page instead of the real tarball. The revised guide still ships four
defects that stop it working.

Output: 3 commits on branch `fix/mq-quickstart-real-tarball` (one per task). No push, no PR, no merge,
no rebase.

The approved spec is LOCKED: /Users/jhogan/.claude/plans/wise-churning-sketch-of-1ed91d06-b922-4d48-b237-a09bdb291c5f.md
(workstreams A-F and Verification 1-6 are in scope; workstream G, the Confluent docs feedback draft, is
OUT of scope for the executor). Do not revisit its decisions.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@/Users/jhogan/.claude/plans/wise-churning-sketch-of-1ed91d06-b922-4d48-b237-a09bdb291c5f.md
@scenarios/mq-quickstart/tools/zos_lint.py
@scenarios/mq-quickstart/tests/conftest.py
@scenarios/mq-quickstart/tests/test_lint.py

## Ground rules for this executor (from the user's global CLAUDE.md; non-negotiable)

- Repo root: /Users/jhogan/cflt-ai/raw/repos/fsi-dsp. Branch `fix/mq-quickstart-real-tarball` is
  already checked out (off origin/main 4687db8). Do not create another branch.
- Test-first in every task: write the test, run it, confirm it fails FOR THE RIGHT REASON (paste the
  failure; an ImportError, typo or collection error is not the right reason), implement, run, paste
  REAL output. Never paste predicted output.
- Do NOT use sed, awk or shell redirection to modify tracked files. Use Edit/Write. Byte-exact copies
  of new fixture files from the scratchpad use `cp` and are then proven identical with `cmp` or sha256
  (Write could alter trailing whitespace or columns).
- Any shell script you write for gating/counting/measuring starts with `set -euo pipefail` and must
  first be shown to FAIL on a known-bad input. Echo the resolved command before running it.
- Long runs (the real-tarball build, the mutation sweep) start detached with `nohup ... &` and a logfile
  in the scratchpad; poll the log.
- Always print the collected test count. A suite that collects 0 tests is a failure.
- The GSD regression gate is broken in this environment (it evals the literal string `""`). Never treat
  its result as evidence. Run the suites yourself.
- Never `git add -A` / `git add .`. Add explicit paths only. Never commit
  scenarios/mq-quickstart/collections/, out/, .ansible/, any __pycache__/ (the repo-root untracked
  .ansible/, ansible/filter_plugins/__pycache__/ and tests/ansible/__pycache__/ also stay untracked).
  Run `git status --porcelain` before every commit and check the staged list.
- Commit messages end with: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`

## Environment (already prepared; reuse, do not re-derive)

S=/private/tmp/claude-501/-Users-jhogan/1ed91d06-b922-4d48-b237-a09bdb291c5f/scratchpad

- Test command (from scenarios/mq-quickstart):
  `PATH="$S/mqkit-venv/bin:$PATH" $S/mqkit-venv/bin/python -m pytest tests -q -p no:cacheprovider`
  (Python 3.11, ansible-core 2.18.20, ansible-lint, pytest, pyyaml, cryptography. ibm.ibm_zos_core 2.1.0
  is in scenarios/mq-quickstart/collections, gitignored; ansible.cfg sets collections_path=./collections.)
- Baseline on unchanged main: `156 passed in 137.58s` ($S/mqcmp/baseline-pytest.log). The README's
  "152 tests" was already stale before this change.
- Real tarball: $S/realtarball/confluent-connect-8.1.0-zOS.tar.gz, 801,890,847 bytes, sha256
  b45874cb96dabb88cff66007cd61f2d0776c48f673118eabfeb4e381e8fca330 ($S/realtarball/sha256.txt).
  URL https://packages.confluent.io/archive/8.1/confluent-connect-8.1.0-zOS.tar.gz, Last-Modified
  `Mon, 09 Nov 2026 22:50:30 GMT` ($S/realtarball/headers.txt). Verification 1 (RED on the pre-change
  tree) was already captured by the orchestrator in $S/realtarball/red-*; the executor shows GREEN.
- $S/mqcmp/realtarball_check.py: `python realtarball_check.py <scenario_dir> <real_tarball> <topdir> <workdir>`;
  runs preflight's tarball check + the build play against the real tarball using the kit's own test
  helpers; prints PREFLIGHT/BUILD rc, bundle entry count + format, and each launcher's mode + shebang;
  exit 0 only if both pass.
- $S/mqcmp/tarball-listing.txt: `tar -tvzf` of the real tarball (1,610 entries; path is the last field).
- $S/zos-tarball-extract/confluent-connect-8.1.0-zOS/: real bin/connect-distributed (2,761 B),
  bin/kafka-run-class (15,892 B) (both `#!/bin/bash`, Apache-2.0 headers), etc/kafka/connect-log4j2.yaml,
  etc/kafka/connect-distributed.properties, README.
- $S/mqcmp/guide-rev/: the 7 verbatim revised-guide excerpts (connect-distributed.properties,
  connect.env, start-connect.sh, KAFCONN.jcl with exact PDF columns, racdcert.tso,
  mq-source-connector.json, mq-sink-connector.json). $S/mqcmp/lint-revised.txt = current lint (11
  findings, pre-change rules). $S/mqcmp/lint-original.txt = original guide (101 findings, pre-change
  rules). $S/mqcmp/revised.txt / revised.raw.txt = full revised-guide text (439 lines).
  $S/mqcmp/jcl_cols.py + $S/mqcmp/p9.bbox.html = how the JCL columns were rebuilt from PDF glyph
  coordinates.
- Revised PDF: "/Users/jhogan/Downloads/Confluent Connect on Z with IBM MQ Quickstart (Revised).pdf"
  (317,621 B, 9 pages).
- Evidence for citations: $S/cfdocs/license.md (Centralized License, lines 20-110),
  $S/cfdocs/connect-security.md (REST HTTPS, lines 615-660), $S/cfdocs/mq-sink-config.md
  (mq.hostname / mq.connection.list, lines 15-35), $S/cfdocs/connect-zos.md (PROC example with
  PATHMODE=(SIRWXU), FILEDATA=TEXT at lines 159-165), $S/cfdocs/llms.txt,
  $S/mqcmp/DefaultSslEngineFactory-4.1.java (lines 272-273 default trust; 307-327 createTruststore;
  373 Files.newInputStream), $S/mqcmp/log4j-sysprops.html (Log4j property-source priorities).
- shellcheck is not on the system PATH, but the orchestrator installed ShellCheck 0.11.0 into the
  scratch venv (PyPI `shellcheck-py`): `$S/mqkit-venv/bin/shellcheck`. It IS run (Verification 3):
  `$S/mqkit-venv/bin/shellcheck preflight.sh tests/fixtures/bin/ssh`, and paste the output.

## Facts already established (verified during planning)

- Real `bin/connect-distributed` line 76: `exec $(dirname $0)/kafka-run-class $EXTRA_ARGS
  org.apache.kafka.connect.cli.ConnectDistributed "$@"`, so both shebangs still need the rewrite.
- Real `bin/connect-distributed` lines 44-56: it sets `KAFKA_LOG4J_OPTS=-Dlog4j2.configurationFile=...`
  ONLY WHEN `KAFKA_LOG4J_OPTS` is unset (the revised guide leaves it unset). The E6 message must say
  this precisely, not "always".
- zos_lint `kind_of()` dispatches on file extension; the real launchers have NO extension, so after the
  rename they would be silently skipped by the build's lint and by `test_rendered_output_is_clean`
  (checked would drop from 11 to 9). Task 1 must make `kind_of()` lint them.
- tests/test_rest_api.py loads `SCENARIO.parent.parent / "tests" / "ansible" / "fake_connect_rest.py"`
  (repo-root tests/ansible). A mutation scratch copy must preserve `<root>/scenarios/mq-quickstart` AND
  `<root>/tests/ansible/`.
- `confluent_topic_security` (vars/derived.yml:110) is used only by vars/connectors.yml:49,53.
- conftest.py's `UPSTREAM` constant is used only by `build_fake_archives`; test_lint.py defines its own.
- The kit uploads its own worker properties to `{{ connect_config_dir }}`; it never edits the tarball's
  etc/kafka in place.

<interfaces>
Current zos_lint contracts the executor changes (tools/zos_lint.py):

```python
RULES = {...}            # rule id -> message; Finding.__str__ = "RULE path:line MESSAGE: detail"
WORKER_REQUIRED = ("bootstrap.servers", "group.id", "config.storage.topic", "offset.storage.topic",
                   "status.storage.topic", "plugin.path", "listeners")
STDENV_FORBIDDEN = ("KAFKA_CONNECT_PLUGINS", "CLASSPATH", "LOG4J_CONFIGURATION_FILE")
CONNECTOR_REQUIRED = ("connector.class", "mq.queue.manager", "mq.transport.type",
                      "jms.destination.name", "confluent.topic.bootstrap.servers")
def lint_properties(path, text) -> list[Finding]   # P1-P5; P4 only when basename == connect-distributed.properties
def lint_stdenv(path, text) -> list[Finding]       # E1-E10
def lint_script(path, text) -> list[Finding]       # S2 shebang; S1 only for start-connect.sh
def lint_connector(path, text) -> list[Finding]    # C1-C4; sink if "Sink" in connector.class
def kind_of(path) -> callable | None               # by extension; None = not checked
def lint_paths(paths) -> (checked:int, findings:list)
```

Current test helpers (tests/conftest.py): `SCENARIO`, `FIXTURES`, `TOPDIR = "confluent-connect-zos"`,
`PLUGIN`, `build_fake_archives(dest) -> (tarball, connector_zip)`, `fake_keystore`, `fake_rest_files`,
`run_site(workdir, *extra_vars, tags="build", skip_tags="preflight", env=None) -> (proc, out_dir)`,
`run_build`, session fixture `rendered` (out dir of one cp/mtls build).
tests/test_preflight.py: `run(zos_dir, archives, **env_overrides) -> (proc, lines)`, `fails(lines)`.

Expected lint result on tests/fixtures/guide-revised/ AFTER Task 2 (derived from the current 11
findings: minus the 2 C4 confluent.topic.bootstrap.servers, plus P6x4, P4 confluent.license, C4 sink):

| file | rules (exact set) | details |
|---|---|---|
| connect-distributed.properties | {P4, P6} | P4: listeners, confluent.license; P6 x4: ssl.truststore.location with prefixes '', producer., consumer., confluent.topic. |
| connect.env | {E6, E9} | E6: LOG4J_CONFIGURATION_FILE (line 7); E9: PATH, KAFKA_LOG4J_OPTS, LOG_DIR |
| KAFCONN.jcl | {J1, J5} | J1 lines 3 (74 cols), 9 (72), 11 (72); J5 line 3 (PARM ends col 74) |
| mq-sink-connector.json | {C4} | mq.hostname or mq.connection.list |
| mq-source-connector.json | {} | clean |
| racdcert.tso | {} | clean |
| start-connect.sh | {} | clean |
| total | 15 findings, 7 files | |

If the measured result differs, stop and explain why before changing either the rules or the table.
</interfaces>

## Deviations from the spec text (necessary consequences; state each in the SUMMARY)

1. zos_lint `kind_of()` gains the two extensionless launcher names (spec does not mention it; without it
   workstream A silently drops S2 coverage of the real launchers and breaks the 11-files-checked test).
2. The corrected guide marks 8 lint blocks, not 7: the 7 guide-revised kinds plus `connect-log4j2.yaml`
   (spec F item 6 adds a log4j2 yaml; leaving it unmarked would give up L1 coverage of it). Fallback if
   the user vetoes: leave the yaml unmarked, expect 7, and say L1 coverage of the guide's yaml is given up.
3. Under the new rules the revised guide has 15 findings, not 11. The README reports both measurements
   and says which rule set produced each (spec E's "101 to 11" was measured with the pre-change rules).
4. Three commits (one per task, per the orchestrator constraint), not one per workstream.
5. The PDF and corrected guide go in `scenarios/mq-quickstart/reference/` (where
   connect-on-z-quickstart-2025-08.pdf already lives), not the repo-root `reference/` (Java reference
   implementations).
6. All README edits, including workstream B's README bullets, happen in Task 3 so README.md is edited once.
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Workstream A: use the real tarball layout; prove it against the real tarball (Verification 2)</name>
  <files>scenarios/mq-quickstart/tests/fixtures/confluent-zos/bin/connect-distributed, scenarios/mq-quickstart/tests/fixtures/confluent-zos/bin/kafka-run-class, scenarios/mq-quickstart/tests/fixtures/confluent-zos/layout.txt, scenarios/mq-quickstart/tests/fixtures/confluent-zos/README.md, scenarios/mq-quickstart/tests/test_layout.py, scenarios/mq-quickstart/tests/conftest.py, scenarios/mq-quickstart/tests/test_preflight.py, scenarios/mq-quickstart/tests/test_render.py, scenarios/mq-quickstart/tests/test_lint.py, scenarios/mq-quickstart/tests/fixtures/inputs.test.yml, scenarios/mq-quickstart/vars/derived.yml, scenarios/mq-quickstart/preflight.sh, scenarios/mq-quickstart/tasks/build.yml, scenarios/mq-quickstart/tasks/install.yml, scenarios/mq-quickstart/templates/start-connect.sh.j2, scenarios/mq-quickstart/templates/connect.env.j2, scenarios/mq-quickstart/inputs.example.yml, scenarios/mq-quickstart/tools/zos_lint.py</files>
  <behavior>
    - test_layout: every tarball-relative path the kit references (collected from vars/derived.yml connect_scripts_to_convert, tasks/build.yml strings containing `connect_tarball_topdir }}/<path>` plus the layout-check loop's quoted literals, templates/start-connect.sh.j2 `connect_home }}/<path>`, and preflight.sh's `for path in ...; do` list in the Connect tarball block plus its `${CONNECT_TOPDIR}/<dir>/` literals) is present in layout.txt as `<topdir>/<path>` (directories compared with a trailing slash). The collected set is printed and must include bin/connect-distributed, bin/kafka-run-class and etc/kafka (zero-collected guard).
    - test_layout: the topdir in inputs.example.yml, tests/fixtures/inputs.test.yml and conftest.TOPDIR all equal layout.txt's top directory `confluent-connect-8.1.0-zOS`.
    - test_layout: every `bin/` member of the fake tarball from build_fake_archives() is in layout.txt (the fake cannot invent launchers), and the fake's two launchers are byte-identical to the vendored tests/fixtures/confluent-zos/bin files.
    - test_preflight wrong-layout test: a tarball with the Apache layout UNDER THE CORRECT topdir (confluent-connect-8.1.0-zOS/bin/connect-distributed.sh, bin/kafka-run-class.sh, config/connect-distributed.properties) gives exit 1 and a single `[FAIL] Connect tarball — missing ...` line naming `confluent-connect-8.1.0-zOS/bin/connect-distributed`, `.../bin/kafka-run-class` and `.../etc/kafka/`.
    - test_render bundle test: bundle members `<TOPDIR>/bin/connect-distributed` and `<TOPDIR>/bin/kafka-run-class` have exec bits and first line `#!/usr/lpp/IBM/foz/v1r1/bin/bash`.
    - test_lint: S2 fires on the vendored real tests/fixtures/confluent-zos/bin/connect-distributed and bin/kafka-run-class (`#!/bin/bash`), which proves kind_of() examines extensionless launchers; test_rendered_output_is_clean still checks exactly 11 files with 0 findings using the new TOPDIR.
  </behavior>
  <action>
Implements spec workstream A. Work in scenarios/mq-quickstart.

Step 1, fixtures (byte-exact). In a NEW empty scratch dir ($S/realtarball/vendor-<timestamp>), extract only the two launchers from the REAL tarball (first re-check its sha256 equals b45874cb...; abort if not). Compare their sha256 with $S/zos-tarball-extract/confluent-connect-8.1.0-zOS/bin/ copies; they must match. `cp` them to tests/fixtures/confluent-zos/bin/{connect-distributed,kafka-run-class}, chmod 0644 (conftest stores launchers without exec bits on purpose), prove identical with sha256. Confirm both still carry the Apache-2.0 header (do not edit them). Write tests/fixtures/confluent-zos/layout.txt with exactly these lines, each copied from the real listing: `confluent-connect-8.1.0-zOS/`, `confluent-connect-8.1.0-zOS/bin/`, `confluent-connect-8.1.0-zOS/bin/connect-distributed`, `confluent-connect-8.1.0-zOS/bin/kafka-run-class`, `confluent-connect-8.1.0-zOS/etc/kafka/`, `confluent-connect-8.1.0-zOS/share/java/`, `confluent-connect-8.1.0-zOS/share/java/kafka/`. Prove every line is an exact path in the real tarball with a `set -euo pipefail` check against a fresh `tar -tzf` names-only listing written to the scratchpad (count must be 1,610); first show the check FAILS on a known-bad line (e.g. `confluent-connect-8.1.0-zOS/bin/connect-distributed.sh`). Write tests/fixtures/confluent-zos/README.md: tarball URL, Last-Modified (2026-11-09 22:50:30 GMT), size, tarball sha256, each vendored file's in-archive path + sha256 + Apache-2.0 note, how layout.txt was produced and checked, and that the Apache 4.1 scripts in tests/fixtures/upstream/ stay for the upstream lint tests.

Step 2, tests first (RED). conftest.py: TOPDIR = `confluent-connect-8.1.0-zOS`; build_fake_archives() adds TOPDIR/bin/connect-distributed and TOPDIR/bin/kafka-run-class from the vendored fixtures (mode 0o644), TOPDIR/etc/kafka/connect-distributed.properties instead of config/, keeps share/java/kafka/kafka-clients.jar and the non-ASCII NOTICE (the pax/ustar test needs it); update its docstring (Confluent's real z/OS launchers, not apache/kafka 4.1); remove the now-orphaned UPSTREAM constant. test_preflight.py: CONNECT_TOPDIR uses conftest.TOPDIR; rewrite test_tarball_without_the_documented_layout_fails per the behavior block (rename it to say "Apache layout"). test_render.py: bundle test script names become bin/connect-distributed and bin/kafka-run-class. test_lint.py: add the S2-on-vendored-launchers parametrized test; test_rendered_output_is_clean uses conftest.TOPDIR instead of the literal. tests/fixtures/inputs.test.yml: connect_tarball_topdir: confluent-connect-8.1.0-zOS. Create tests/test_layout.py per the behavior block (use yaml.safe_load for the .yml files and targeted regexes for the .j2 and preflight.sh; print the collected paths). Run the suite and paste the failure. Expected right reasons: preflight `[FAIL] Connect tarball — missing confluent-connect-8.1.0-zOS/bin/connect-distributed.sh ... config/`, the build failing its layout assert, and test_layout naming `bin/connect-distributed.sh` / `config` as absent from layout.txt. If anything fails for a different reason (import, fixture path, typo), fix the test first.

Step 3, implement (GREEN). vars/derived.yml: connect_scripts_to_convert = bin/connect-distributed, bin/kafka-run-class; fix the comment above it (the real 8.1.0 names; Confluent's page lists .sh names that the archive does not have). preflight.sh (lines 124-137): check bin/connect-distributed and bin/kafka-run-class (exact-line match, as now) and the `${CONNECT_TOPDIR}/etc/kafka/` prefix instead of config/; ok message says `bin/ and etc/kafka/`. tasks/build.yml: `creates:` (line 171) uses bin/kafka-run-class; the layout assert loops over connect_scripts_to_convert + ['etc/kafka'] and its name says the real 8.1.0 layout; the shebang comment (lines 186-189) names bin/connect-distributed exec'ing bin/kafka-run-class (line 76 of the real script); lint argv (lines 281-282) uses the extensionless names. templates/start-connect.sh.j2:28 execs `{{ connect_home }}/bin/connect-distributed`. inputs.example.yml:26 default `confluent-connect-8.1.0-zOS`, with a comment that Confluent's page says confluent-connect-zos but the real archive does not. Comments naming the .sh files: tasks/install.yml:7-8 and the Jinja comment in templates/connect.env.j2 (lines 14, 16). tools/zos_lint.py: kind_of() returns lint_script for basenames `connect-distributed` and `kafka-run-class` (deviation 1; a small LAUNCHERS tuple). Do not touch tests/fixtures/upstream/. Run the full suite (print collected count; expect > 156 passed, 0 failed) and `ansible-playbook site.yml -i tests/fixtures/inventory.test.yml -e @tests/fixtures/inputs.test.yml --syntax-check` from the venv; `$S/mqkit-venv/bin/shellcheck preflight.sh tests/fixtures/bin/ssh` (must be clean).

Step 4, Verification 2 (real tarball, GREEN). Check `df -h $S` (needs about 4 GB free). Run $S/mqcmp/realtarball_check.py detached: nohup, venv python with -I, args (scenario dir, real tarball, `confluent-connect-8.1.0-zOS`, $S/realtarball/green-<timestamp>), log to $S/realtarball/green-<timestamp>.log; poll the log. Paste the log. Required: exit 0; `[ ok ] Connect tarball` line; BUILD rc=0; bundle format=ustar; exactly 2 launcher lines, each mode=755 and shebang=#!/usr/lpp/IBM/foz/v1r1/bin/bash (gate with a grep count == 2, proven to fail on the red log first). Also count bundle members under `confluent-connect-8.1.0-zOS/` with a small python -I tarfile read and show it equals the real listing's 1,610; if not, investigate and report, do not fudge. Cite the orchestrator's RED runs in $S/realtarball/red-* alongside. The green build dir may be deleted after the numbers are recorded; keep the log.

Step 5, commit (explicit paths only): `fix(mq-quickstart): use the real Connect on z/OS 8.1.0 tarball layout`, body summarizing the layout change, the vendored launchers + layout.txt drift test, the kind_of() change, and the real-tarball green result (sha256 + 1,610 entries), ending with the Co-Authored-By line.
  </action>
  <verify>
    <automated>cd /Users/jhogan/cflt-ai/raw/repos/fsi-dsp/scenarios/mq-quickstart && S=/private/tmp/claude-501/-Users-jhogan/1ed91d06-b922-4d48-b237-a09bdb291c5f/scratchpad && PATH="$S/mqkit-venv/bin:$PATH" $S/mqkit-venv/bin/python -m pytest tests -q -p no:cacheprovider 2>&1 | tail -3 && PATH="$S/mqkit-venv/bin:$PATH" ansible-playbook site.yml -i tests/fixtures/inventory.test.yml -e @tests/fixtures/inputs.test.yml --syntax-check && grep -c 'shebang=#!/usr/lpp/IBM/foz/v1r1/bin/bash' $S/realtarball/green-*.log</automated>
  </verify>
  <done>Suite green with collected count printed (> 156, 0 failed) and the RED-for-the-right-reason output pasted from before the fix; syntax-check passes; realtarball_check.py exits 0 on the real tarball with ustar, 1,610 topdir entries and 2 launchers at 755 with z/OS bash; vendored launchers byte-identical to the real archive; commit 1 on the branch with only Task 1 paths staged.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Workstreams B + C: license in the worker; a lint rule for each revised-guide defect</name>
  <files>scenarios/mq-quickstart/templates/connect-distributed.properties.j2, scenarios/mq-quickstart/vars/connectors.yml, scenarios/mq-quickstart/vars/derived.yml, scenarios/mq-quickstart/tools/zos_lint.py, scenarios/mq-quickstart/tests/test_render.py, scenarios/mq-quickstart/tests/test_rest_api.py, scenarios/mq-quickstart/tests/test_lint.py, scenarios/mq-quickstart/tests/fixtures/guide-revised/connect-distributed.properties, scenarios/mq-quickstart/tests/fixtures/guide-revised/connect.env, scenarios/mq-quickstart/tests/fixtures/guide-revised/start-connect.sh, scenarios/mq-quickstart/tests/fixtures/guide-revised/KAFCONN.jcl, scenarios/mq-quickstart/tests/fixtures/guide-revised/racdcert.tso, scenarios/mq-quickstart/tests/fixtures/guide-revised/mq-source-connector.json, scenarios/mq-quickstart/tests/fixtures/guide-revised/mq-sink-connector.json, scenarios/mq-quickstart/tests/fixtures/guide-revised/README.md</files>
  <behavior>
    - test_render (rewrite of test_cp_license_client_uses_the_same_mtls_identity, renamed for the worker): rendered connect-distributed.properties has `confluent.license=` (empty in test inputs = explicit trial), `confluent.topic.bootstrap.servers=kafka-0.cp.test:9093,kafka-1.cp.test:9093`, `confluent.topic.replication.factor=3`, and confluent.topic. security.protocol=SSL, ssl.keystore.type=PKCS12, ssl.keystore.location=/u/kafconn/config/ssl/kafka-client.p12, ssl.keystore.password=TESTKSPW, ssl.endpoint.identification.algorithm=https; no sasl line.
    - test_render backslash test: `confluent.topic.ssl.keystore.password=pa\\\\ss` in the worker properties (the connector assertion moves there).
    - test_render cc test: worker has confluent.topic.security.protocol=SASL_SSL and a confluent.topic.sasl.jaas.config line containing password="TESTSECRET"; the connector has no keystore key.
    - New test, parametrized over cp and cc (sink enabled so both bodies render): no connector JSON has `confluent.license`, any `confluent.topic.` key, any key ending in `.password`, or any key ending in `sasl.jaas.config`; all values are strings.
    - test_rest_api: the registered PUT body has no `confluent.license` and no `confluent.topic.` key.
    - test_lint GUIDE_REVISED: one test per revised-guide defect: P6 x4 on safkeyring truststore.location (defect 1); J1 on lines 3, 9, 11 and J5 on line 3 of KAFCONN.jcl (defect 2); P4 `listeners` (defect 3); C4 naming mq.hostname / mq.connection.list on the sink (defect 4); P4 `confluent.license` (defect 5); E6 on LOG4J_CONFIGURATION_FILE whose detail names KAFKA_LOG4J_OPTS and the system property (defect 6).
    - test_lint exact sets: for each of the 7 guide-revised files the fired rule set EQUALS the interfaces table (not a subset), and the directory total is 15 findings over 7 files.
    - test_lint SYNTHETIC additions: P6 on `listeners.https.ssl.keystore.location=safkeyringjce://U/R`; C5 on a connector with confluent.license, on one with confluent.topic.ssl.keystore.password, and on one with confluent.topic.sasl.jaas.config; C4 on a bindings sink with neither mq.hostname nor mq.connection.list; and a negative: a sink with mq.connection.list and no mq.hostname does NOT fire C4.
    - Existing GUIDE_DEFECTS, upstream and test_rendered_output_is_clean (11 files, 0 findings) stay green.
  </behavior>
  <action>
Implements spec workstreams B and C. Work in scenarios/mq-quickstart.

Step 1, fixtures. `cp` the 7 files from $S/mqcmp/guide-rev/ into tests/fixtures/guide-revised/ and prove byte-identity with sha256 (KAFCONN.jcl's columns must survive: lines 3, 9, 11 are 74, 72, 72 columns). Compute the revised PDF's sha256 (`shasum -a 256` on the Downloads path). Write tests/fixtures/guide-revised/README.md: source PDF title, 9 pages, size, sha256; extraction method (text from the PDF, as in $S/mqcmp/revised.raw.txt; the PROC's columns rebuilt from glyph x-coordinates of page 9, as $S/mqcmp/jcl_cols.py does over p9.bbox.html; read jcl_cols.py once to describe it accurately); that the excerpts are verbatim, defects included; and the pre-change lint result (11 findings) vs the post-change expectation (15).

Step 2, tests first (RED). Write every test in the behavior block in tests/test_render.py, tests/test_rest_api.py and tests/test_lint.py (follow the GUIDE_DEFECTS pattern at test_lint.py:22-36 and the SYNTHETIC pattern at test_lint.py:60-81; update test_lint's module docstring to mention guide-revised). Run the suite and paste the failures. Right reasons: worker properties lack `confluent.license=`; connector bodies still carry confluent.license and confluent.topic.*; P6/C5 KeyError or not fired; P4 lacks confluent.license; C4 still names confluent.topic.bootstrap.servers.

Step 3, implement B (per spec B). templates/connect-distributed.properties.j2: add a "Confluent license (centralized in the worker)" section after the consumer block with `confluent.license=` rendered from confluent_license (backslashes doubled as props_block does), `confluent.topic.bootstrap.servers={{ kafka_bootstrap }}`, `confluent.topic.replication.factor=3`, then props_block(kafka_client_security, 'confluent.topic.'). Its comment says why: Confluent's license page places license properties in the worker and connectors inherit them, the build is the Enterprise build (kafka_2.13-8.1.0-ce.jar), writing the confluent.topic. block out is explicit even though the worker would infer it, and PUT bodies then carry no secrets. vars/connectors.yml: remove confluent.license and confluent.topic.* from mq_source_config and mq_sink_config, drop combine(confluent_topic_security) so config is the plain map, rewrite the source's license comment to point at the worker. vars/derived.yml: delete confluent_topic_security (nothing else uses it; grep to confirm) and fix the comment at lines 92-95 (the license client is now the worker's confluent.topic. prefix).

Step 4, implement C (per spec C) in tools/zos_lint.py. P6 (new): in lint_properties, a compiled module-level regex matching keys `(^|.)ssl.(keystore|truststore).location` (any prefix); fire when the value starts with `safkeyring` (case-insensitive). Message: Kafka opens the location as a file (DefaultSslEngineFactory), so trust the RACF ring through -Djavax.net.ssl.trustStore in KAFKA_OPTS. P4: append confluent.license to WORKER_REQUIRED (presence only; empty is an explicit trial). C4: drop confluent.topic.bootstrap.servers from CONNECTOR_REQUIRED; for Sink connectors require mq.hostname or mq.connection.list (one finding whose detail names both). C5 (new): fire per key in a connector config that is `confluent.license`, ends with `.password`, or ends with `sasl.jaas.config`; message says it is stored in the Connect configs topic and belongs in the worker config. E6: make STDENV_FORBIDDEN a name-to-reason mapping and put the reason in the finding detail: KAFKA_CONNECT_PLUGINS (nothing reads it; use plugin.path), CLASSPATH (breaks plugin isolation; put the MQ jar in each connector's lib/), LOG4J_CONFIGURATION_FILE (Log4j reads it, but bin/connect-distributed sets -Dlog4j2.configurationFile when KAFKA_LOG4J_OPTS is unset and Log4j ranks that system property above the environment variable; set KAFKA_LOG4J_OPTS). Generalize RULES["E6"]'s wording accordingly. Update the module header comment to cover the revised guide. Keep everything else byte-for-byte.

Step 5, run. Full suite (print collected count, 0 failed). Run `python tools/zos_lint.py tests/fixtures/guide-revised` and `python tools/zos_lint.py tests/fixtures/guide` and paste both summary lines and the guide-revised findings (Verification 4, first half); they feed the README in Task 3. Syntax-check as in Task 1.

Step 6, commit (explicit paths only): `fix(mq-quickstart): centralize the connector license in the worker; lint the revised guide`, ending with the Co-Authored-By line.
  </action>
  <verify>
    <automated>cd /Users/jhogan/cflt-ai/raw/repos/fsi-dsp/scenarios/mq-quickstart && S=/private/tmp/claude-501/-Users-jhogan/1ed91d06-b922-4d48-b237-a09bdb291c5f/scratchpad && PATH="$S/mqkit-venv/bin:$PATH" $S/mqkit-venv/bin/python -m pytest tests -q -p no:cacheprovider 2>&1 | tail -3 && $S/mqkit-venv/bin/python tools/zos_lint.py tests/fixtures/guide-revised | tail -1</automated>
  </verify>
  <done>RED output for the right reasons pasted; suite green with collected count printed; `zos_lint: 7 file(s) checked, 15 finding(s)` on guide-revised with the exact per-file sets in the interfaces table (or a written explanation of any difference); rendered output still 11 files, 0 findings; no connector body carries a license or credential on cp or cc; guide-revised fixtures byte-identical to $S/mqcmp/guide-rev; commit 2 on the branch.</done>
</task>

<task type="auto" tdd="true">
  <name>Task 3: Workstreams D + E + F: RACF LISTRING (verify first), README, PDF + corrected guide; Verification 3-6</name>
  <files>scenarios/mq-quickstart/templates/gated/RACFRING.jcl.j2, scenarios/mq-quickstart/vars/derived.yml, scenarios/mq-quickstart/tests/test_render.py, scenarios/mq-quickstart/README.md, scenarios/mq-quickstart/reference/connect-on-z-quickstart-revised-2026-11.pdf, scenarios/mq-quickstart/reference/connect-on-z-quickstart-corrected.md, scenarios/mq-quickstart/tests/test_guide.py</files>
  <behavior>
    - (Only if D is confirmed) test_render: rendered jcl/RACFRING.jcl has exactly two `EXEC PGM=IKJEFT1B` steps; the first step's SYSTSIN holds exactly one command, `RDEFINE FACILITY IRR.DIGTCERT.LISTRING UACC(NONE)`; the PERMIT IRR.DIGTCERT.LISTRING command is in the second step; the second EXEC has no COND=; gates.txt's RACFRING line says the profile is defined if absent. J-rule cleanliness is covered by test_rendered_output_is_clean (jcl/ is linted, still 11 files, 0 findings).
    - test_guide: every `<!-- lint: NAME -->` marker immediately followed by a fenced block is extracted; no duplicate names; the name set EQUALS {connect-distributed.properties, connect.env, start-connect.sh, KAFCONN.jcl, racdcert.tso, mq-source-connector.json, mq-sink-connector.json, connect-log4j2.yaml} (deviation 2).
    - test_guide: zos_lint over the extracted files reports checked == len(expected) (> 0) and findings == [].
    - test_guide: the sha256 recorded in the corrected guide's header equals hashlib.sha256 of reference/connect-on-z-quickstart-revised-2026-11.pdf.
  </behavior>
  <action>
Implements spec workstreams D, E, F and Verification 3-6. Work in scenarios/mq-quickstart.

Step 1, workstream D: verify before changing. Use WebFetch on IBM documentation (ibm.com/docs, z/OS Security Server RACF Command Language Reference PERMIT, and RACF Messages and Codes ICH06004I) to establish whether `PERMIT IRR.DIGTCERT.LISTRING CLASS(FACILITY) ...` fails when the FACILITY profile does not exist. Also look for IBM's statement of how IKJEFT1B handles a non-zero command return code (TSO/E docs). Record the exact URLs and quoted sentences. If confirmed: test first (behavior block; paste RED: no RDEFINE), then add a separate first step to templates/gated/RACFRING.jcl.j2 (8-char step name such as DEFPROF, PGM=IKJEFT1B, its own SYSTSPRT/SYSTSIN, the single command `RDEFINE FACILITY IRR.DIGTCERT.LISTRING UACC(NONE)`), ahead of the existing TSO step, with no COND= on the TSO step, plus uppercase //* comments in the file's style: a second step because IKJEFT1B ends a step at the first non-zero return code and an already-defined profile (RC 8) must not block the PERMIT; RC 8 from that step is expected when the profile exists. Update the approval_gates_all RACFRING text in vars/derived.yml to say the profile is defined if absent. Run; paste GREEN. If NOT confirmed (docs unreachable or say otherwise): change nothing, and record "not confirmed, no change" with the URLs tried; skip spec F item 9 and mutation 7.

Step 2, PDF. `cp` the revised PDF from ~/Downloads to reference/connect-on-z-quickstart-revised-2026-11.pdf; prove the sha256 matches the source and the value recorded in tests/fixtures/guide-revised/README.md (deviation 5: scenario-local reference/).

Step 3, test first for F. Write tests/test_guide.py per the behavior block (regex over the Markdown for the marker, then a fenced block opened by ``` plus an optional language tag; write each block to tmp_path/NAME; use the zos_lint fixture). Run; paste RED (guide file missing).

Step 4, workstream F: write reference/connect-on-z-quickstart-corrected.md. Keep the revised guide's structure and wording ($S/mqcmp/revised.txt) and change ONLY spec F items 1-12: (1) trust via KAFKA_OPTS `-Djavax.net.ssl.trustStore=safkeyringjce://KAFUSER/KafkaRing -Djavax.net.ssl.trustStoreType=JCERACFKS` with no ssl.truststore.* on any prefix, and fix the RACF section's sentence; (2) PROC: PARM filling to column 71 and resuming in column 16, PATHMODE lines at 71 columns or fewer using PATHMODE=(SIRWXU) plus FILEDATA=TEXT as in $S/cfdocs/connect-zos.md:159-165; (3) REST: listeners=https://0.0.0.0:8083, rest.advertised.listener/host.name/port, and the full listeners.https.ssl.* set with ssl.client.auth=required and separate REST stores (mirror connect_rest_listener_ssl in vars/derived.yml), plus a note that REST has no RBAC; (4) sink mq.hostname=localhost with a caveat that it is unverified on sink 2.1.2; (5) confluent.license in the worker config with the confluent.topic.* block (no truststore); (6) KAFKA_LOG4J_OPTS in STDENV plus a connect-log4j2.yaml block whose Console appender has charset IBM-1047 (model on templates/connect-log4j2.yaml.j2); (7) "Replace the contents of etc/kafka/connect-distributed.properties", not "edit"; (8) link the allclient jar only, with an escape hatch for adding the other two if a class is missing; (9) the LISTRING RDEFINE only if Step 1 confirmed it; (10) the license-inheritance sentence corrected (the license client inherits the worker's settings; only producers and consumers need prefixes); (11) an at-least-once note for source 12.1.1, consumers must be idempotent (FSI); (12) the z/OS note: Confluent certifies V2R4, which IBM no longer services; the kit requires V2R5 or later. The corrected STDENV must also carry PATH and LOG_DIR (E9). Header records the source PDF name and its sha256. Put `<!-- lint: NAME -->` on its own line directly before each of the 8 fenced blocks; keep columns exact in KAFCONN.jcl (no tabs, no trailing blanks). Close with "Changes from the revised PDF": one entry per change, each with its evidence (rule ID and source: Confluent license page; connect-security REST TLS section; IBM MQ Sink config reference; Kafka 4.1 DefaultSslEngineFactory lines 272-273 and 373; Log4j property-source priorities; real bin/connect-distributed lines 44-56; the IBM RACF source from Step 1). Run test_guide; paste GREEN.

Step 5, workstream E: README.md edits. (a) Layout: state the real 8.1.0 layout (confluent-connect-8.1.0-zOS/bin/connect-distributed, bin/kafka-run-class, etc/kafka/, no .sh, no config/), and that Confluent's z/OS page has .sh scripts, config/, `cd confluent-connect-zos` and the wrong archive name in its gunzip step. (b) Defect-table row at line 202: the license client does inherit the worker's settings; only producers and consumers need prefixes; the kit now sets the license and confluent.topic.* in the worker. Row 200: add the RDEFINE if D confirmed. (c) Delivery-semantics bullets (lines 219-220, 236-239): the worker's license client; a license change now takes a rolling worker restart; secrets are no longer in the -configs topic; not verified: the centralized license at runtime on the z/OS build. (d) New section "The revised guide (2026-11)": findings measured in Task 2 for both rule sets (101 and 11 with the pre-change rules; the post-change counts measured in Task 2, deviation 3); what remains in the revised guide, by rule ID; link to reference/connect-on-z-quickstart-corrected.md and the PDF. (e) z/OS level (lines 17, 102): Confluent certifies V2R4, which IBM no longer services; the kit requires V2R5 or later (ibm_zos_core 2.1); an open question for Confluent. (f) Sources: the license page, the REST TLS section of the Connect security page, the IBM MQ Sink config reference, Kafka 4.1 DefaultSslEngineFactory lines 272-273 and 373, Log4j's property-source priorities, the real tarball listing (Confluent's z/OS 8.1.0 bin/connect-distributed and bin/kafka-run-class), the IBM RACF source from Step 1, and a note that llms.txt lacks the self-managed IBM MQ Source/Sink pages. (g) "What the tests prove" and counts: real launchers instead of apache/kafka 4.1 in test_render; the Apache-layout preflight test; test_layout; guide-revised exact sets plus P6/C5/C4-sink; test_guide; the RACFRING test if added; the test count from the final `pytest -v` run (replace "152"); the mutation line updated with this change's mutation count. Touch nothing else.

Step 6, Verification 3 (paste real output for each): `python -m pytest tests -v -p no:cacheprovider` (print `collected N items`; N > 156, 0 failed); `ansible-playbook site.yml -i tests/fixtures/inventory.test.yml -e @tests/fixtures/inputs.test.yml --syntax-check`; `ansible-lint site.yml tasks vars`; `$S/mqkit-venv/bin/shellcheck preflight.sh tests/fixtures/bin/ssh` (ShellCheck 0.11.0 from the scratch venv; must be clean; paste output). Verification 4: zos_lint on tests/fixtures/guide-revised gives the exact expected findings (15, per the interfaces table); test_guide's lint gives 0 findings with 8 files checked.

Step 7, Verification 5, the mutation sweep (all tasks' new or changed tests, run before commit 3). Write $S/mqcmp/mutate_mq.py (outside the repo). It records a sha256 manifest of every file under scenarios/mq-quickstart (excluding collections/, out/, .ansible/, __pycache__/, .pytest_cache/) before and after. Each mutant: copy to $S/mut-mq/<name>/scenarios/mq-quickstart (exclusions as above, but include collections/) plus the repo-root tests/ansible/ to $S/mut-mq/<name>/tests/ansible/; apply ONE exact-string replacement whose anchor must occur exactly once (otherwise ABORT: a harness error, never a pass); run the full suite with `-q -p no:cacheprovider -rf` from the copy. A mutant counts as RED only when pytest exits 1, the collected count equals the control's, and the intended test id is among the failures. Prove the harness first: a deliberately missing anchor must abort, and the control (no change) must exit 0. Run detached with nohup, in batches of at most 4 parallel copies, one log per mutant. Mutants (spec V5 first): M1 revert one renamed path (vars/derived.yml bin/kafka-run-class to bin/kafka-run-class.sh), expecting test_layout and the bundle test; M2 put the license back in the connectors (confluent.license in mq_source_config), expecting the no-secrets test and test_rest_api; M3 disable P6's regex (replace with a never-matching pattern), expecting the P6 guide-revised and synthetic tests; M4 drop the sink-hostname check, expecting the C4 sink tests; M5 re-add `LOG4J_CONFIGURATION_FILE=...` to the corrected guide's connect.env block, expecting test_guide; M6 break a PROC column in the corrected guide (one extra blank before PARM's continuation), expecting test_guide; M7 remove the RDEFINE step (only if D confirmed), expecting the RACFRING test. Plus, for the other new or changed tests: M8 make preflight's launcher check a prefix match (Apache-layout test); M9 remove the launcher names from kind_of() (S2-on-vendored and the 11-files test); M10 remove confluent.license from WORKER_REQUIRED (P4 defect test and exact set); M11 re-add confluent.topic.bootstrap.servers to CONNECTOR_REQUIRED (source exact set); M12 disable C5 (synthetic C5); M13 revert the LOG4J_CONFIGURATION_FILE E6 reason to the old generic text (E6 detail test); M14 remove the confluent.topic. props_block from the worker template (worker-license test); M15 drop the backslash doubling on the confluent.license / props_block lines (backslash test); M16 delete one `<!-- lint: -->` marker from the corrected guide (exact-set test); M17 change one hex digit of the recorded PDF sha256 (sha test). Paste a table: mutant, rc, collected, failing test ids, verdict. Any mutant that stays green is a DEFECT in the test: fix the test, re-run that mutant, and report it. Then show the before/after manifests are identical and `git status --porcelain` shows only this task's intended files.

Step 8, Verification 6 and commit. Restate that no GSD regression-gate result was used as evidence. Commit 3 (explicit paths only): `fix(mq-quickstart): define the LISTRING profile, correct the README, add the corrected guide` (drop the LISTRING clause if D was not confirmed), ending with the Co-Authored-By line. After committing: `git status --porcelain` (no tracked changes) and `git diff --numstat HEAD` (empty). Report `git log --oneline -4`. No push, no PR.
  </action>
  <verify>
    <automated>cd /Users/jhogan/cflt-ai/raw/repos/fsi-dsp/scenarios/mq-quickstart && S=/private/tmp/claude-501/-Users-jhogan/1ed91d06-b922-4d48-b237-a09bdb291c5f/scratchpad && PATH="$S/mqkit-venv/bin:$PATH" $S/mqkit-venv/bin/python -m pytest tests -v -p no:cacheprovider 2>&1 | grep -E '^collected|passed|failed' && PATH="$S/mqkit-venv/bin:$PATH" ansible-lint site.yml tasks vars && PATH="$S/mqkit-venv/bin:$PATH" $S/mqkit-venv/bin/python -m pytest tests/test_guide.py -q -p no:cacheprovider && git -C /Users/jhogan/cflt-ai/raw/repos/fsi-dsp diff --numstat HEAD</automated>
  </verify>
  <done>D verified with IBM URLs recorded, and RACFRING changed only if confirmed (else "not confirmed, no change"); the PDF is committed byte-identical with its sha256 recorded and tested; the corrected guide gives 8 blocks extracted, 8 checked, 0 findings; README corrected per E with measured counts; Verification 3 outputs pasted (shellcheck run from the scratch venv, clean); every mutant RED in its intended test, control green, harness proven against a missing anchor, manifests identical; commit 3 on the branch; working tree clean.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| controller -> Connect REST API (PUT /connectors/{name}/config) | Connector configs persist in the connect-configs Kafka topic, readable by anyone with topic read |
| downloaded tarball / PDF -> repo | Third-party artifacts become committed fixtures in a PUBLIC repo |
| scratch mutation copies -> real tree | The mutation sweep must not alter tracked files |

## STRIDE Threat Register

| Threat ID | Category | Component | Disposition | Mitigation Plan |
|-----------|----------|-----------|-------------|-----------------|
| T-jcd-01 | Information disclosure | vars/connectors.yml PUT bodies | mitigate | License and confluent.topic.* credentials move to the worker properties (0600 under out/, uploaded to z/OS); new C5 lint rule fails the build if any connector body carries confluent.license, *.password or sasl.jaas.config; cp and cc tests assert it |
| T-jcd-02 | Tampering | vendored launchers in tests/fixtures/confluent-zos/bin | mitigate | Extracted from the real tarball after re-checking its sha256 (b45874cb...); per-file sha256 recorded in the provenance README; Apache-2.0 headers kept intact |
| T-jcd-03 | Information disclosure | revised PDF committed to a public repo | accept | Locked user decision (spec "Decisions"); its excerpts use placeholder secrets (YOUR_KEYSTORE_PASSWORD) only |
| T-jcd-04 | Elevation of privilege | RACFRING RDEFINE of IRR.DIGTCERT.LISTRING | mitigate | UACC(NONE); the job stays gated (security team submits it); change made only if IBM docs confirm it is needed |
| T-jcd-05 | Tampering | mutation sweep | mitigate | Mutations only in $S/mut-mq copies; sha256 manifest of scenarios/mq-quickstart before and after must match; anchor-not-found aborts |
| T-jcd-06 | Spoofing | Connect REST API (corrected guide) | mitigate | Corrected guide configures listeners=https with ssl.client.auth=required and separate REST stores; states there is no REST RBAC |
</threat_model>

<verification>
1. RED on the pre-change tree against the real tarball: already captured by the orchestrator ($S/realtarball/red-*); cite it.
2. GREEN after Task 1: realtarball_check.py exits 0 on the real tarball: ustar, 1,610 topdir entries, both launchers 755 with #!/usr/lpp/IBM/foz/v1r1/bin/bash.
3. README commands: pytest -v (collected N > 156, 0 failed), --syntax-check, ansible-lint site.yml tasks vars; shellcheck preflight.sh tests/fixtures/bin/ssh (scratch-venv ShellCheck 0.11.0), clean.
4. zos_lint on tests/fixtures/guide-revised: exactly the 15 expected findings; corrected guide: 8 checked, 0 findings.
5. Mutation sweep: every mutant RED in its intended test, control green, harness proven, manifests identical.
6. No GSD regression-gate result used as evidence; all suite output pasted from real runs.
</verification>

<success_criteria>
- Kit preflight + build pass on the real Connect on z/OS 8.1.0 tarball; the tests use its real layout and launchers.
- The connector license lives in the worker; PUT bodies carry no secrets on either target.
- Each of the 6 revised-guide defects has a lint rule and its own test; the exact finding set on the verbatim excerpts is pinned.
- RACFRING defines LISTRING only if IBM confirms it, with the source recorded.
- README is corrected; the revised PDF and a lint-clean corrected Markdown guide are in scenarios/mq-quickstart/reference/.
- 3 commits on fix/mq-quickstart-real-tarball; nothing pushed; working tree clean.
</success_criteria>

<output>
Create `.planning/quick/261127-jcd-fix-mq-quickstart-against-the-real-conne/261127-jcd-SUMMARY.md` when done.
It must list: the 3 commit SHAs; real pasted output for Verification 1-6; the D verdict with IBM URLs;
the mutation table; each deviation (1-6 above) with its reason; and "Surfaced, not done":
shellcheck is not on the system PATH (this run used ShellCheck 0.11.0 from the scratch venv);
zos_lint silently skips an explicitly named file of unknown kind (a possible future exit-2 hardening);
fsi-dsp CI does not run the mq-quickstart tests; bump the cflt-ai submodule pointer after merge; push and
PR to 8BitTacoSupreme/fsi-dsp main only on the user's word.
</output>
