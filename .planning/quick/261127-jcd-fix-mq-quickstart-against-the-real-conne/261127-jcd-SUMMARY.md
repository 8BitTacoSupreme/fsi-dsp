---
phase: quick-261127-jcd
plan: 01
subsystem: scenarios/mq-quickstart
tags: [connect-on-zos, ibm-mq, zos, ansible, lint, racf, confluent-license]
requires: []
provides:
  - Kit preflight and build that pass on the real Connect on z/OS 8.1.0 tarball
  - Vendored real z/OS launchers, layout.txt, and the drift test test_layout.py
  - Centralized connector license in the worker; PUT bodies with no license or credentials
  - zos_lint rules P6 and C5, plus a widened P4, a sink C4 and per-variable E6 reasons
  - Revised-guide fixtures with a pinned finding set (15 findings over 7 files)
  - RACFRING DEFPROF step (RDEFINE IRR.DIGTCERT.LISTRING), confirmed against IBM docs
  - The committed revised PDF and a corrected guide, lint-tested by test_guide.py
affects: [scenarios/mq-quickstart]
tech-stack:
  added: []
  patterns:
    - "Fixture provenance: vendored archive members with tarball sha256 and per-file sha256"
    - "Pinned exact rule sets on verbatim excerpts (no subset checks)"
    - "Lint markers in Markdown, extracted and linted by a test with a pinned name set"
key-files:
  created:
    - scenarios/mq-quickstart/tests/test_layout.py
    - scenarios/mq-quickstart/tests/test_guide.py
    - scenarios/mq-quickstart/tests/fixtures/confluent-zos/{README.md,layout.txt,bin/connect-distributed,bin/kafka-run-class}
    - scenarios/mq-quickstart/tests/fixtures/guide-revised/ (7 excerpts + README.md)
    - scenarios/mq-quickstart/reference/connect-on-z-quickstart-revised-2026-11.pdf
    - scenarios/mq-quickstart/reference/connect-on-z-quickstart-corrected.md
  modified:
    - scenarios/mq-quickstart/{preflight.sh,inputs.example.yml,README.md}
    - scenarios/mq-quickstart/tasks/{build.yml,install.yml}
    - scenarios/mq-quickstart/templates/{start-connect.sh.j2,connect.env.j2,connect-distributed.properties.j2,gated/RACFRING.jcl.j2}
    - scenarios/mq-quickstart/vars/{derived.yml,connectors.yml}
    - scenarios/mq-quickstart/tools/zos_lint.py
    - scenarios/mq-quickstart/tests/{conftest.py,test_preflight.py,test_render.py,test_lint.py,test_rest_api.py,fixtures/inputs.test.yml}
key-decisions:
  - "Workstream D confirmed by IBM docs (PERMIT needs an existing profile; ICH06004I stops command processing; IKJEFT1B terminates on a non-zero RC), so RACFRING now defines the profile in its own first step"
  - "The RACFRING comment does not claim RC 8 for an already-defined profile: IBM documents ICH10102I, not its return code"
  - "The corrected guide marks 8 lint blocks (adds connect-log4j2.yaml), per plan deviation 2"
requirements-completed: [WS-A, WS-B, WS-C, WS-D, WS-E, WS-F, VER-1, VER-2, VER-3, VER-4, VER-5, VER-6]
duration: 70min
completed: 2026-11-27
---

# Quick 261127-jcd: Fix mq-quickstart against the real Connect on z/OS 8.1.0 tarball

**The kit now builds against Confluent's real 802 MB Connect on z/OS 8.1.0 tarball. The connector license lives in the worker, so PUT bodies carry no secrets. Every revised-guide defect has a lint rule and a pinned test. RACFRING defines the LISTRING profile, as IBM's docs require. The revised PDF and a corrected guide that lints clean are committed.**

## Commits (branch fix/mq-quickstart-real-tarball; nothing pushed)

| # | SHA | Message |
|---|---|---|
| 1 | 34781d4 | fix(mq-quickstart): use the real Connect on z/OS 8.1.0 tarball layout |
| 2 | 5e1a8db | fix(mq-quickstart): centralize the connector license in the worker; lint the revised guide |
| 3 | 7e90bb1 | fix(mq-quickstart): define the LISTRING profile, correct the README, add the corrected guide |

After commit 3, `git status --porcelain` showed only the pre-existing untracked `.ansible/`, `ansible/filter_plugins/__pycache__/`, `tests/ansible/__pycache__/` and this `.planning/quick/...` directory, and `git diff --numstat HEAD` was empty. The branch is `fix/mq-quickstart-real-tarball...origin/main [ahead 3]`. All three commits carry the Co-Authored-By trailer. No path under collections/, out/, .ansible/, __pycache__/ or .pytest_cache/ is tracked.

`git log --oneline -4`:

```text
7e90bb1 fix(mq-quickstart): define the LISTRING profile, correct the README, add the corrected guide
5e1a8db fix(mq-quickstart): centralize the connector license in the worker; lint the revised guide
34781d4 fix(mq-quickstart): use the real Connect on z/OS 8.1.0 tarball layout
4687db8 feat: cp_connect TLS/mTLS/basic/bearer auth; mq-quickstart Connect REST API over mTLS by default (#9)
```

The committed bytes were checked with `git show HEAD:<path> | shasum -a 256`:

- revised PDF: `4b1e61c4…8df823`
- `connect-distributed`: `dda8ac56…d4d17a`
- `kafka-run-class`: `7466a078…56403a`
- guide-revised `KAFCONN.jcl`: `037b0df0…d178bd`

All match the sources.

## Verification 1: RED on the unchanged tree, against the real tarball (orchestrator's run, quoted)

Source: `$S/mqcmp/red-realtarball.log` (`S=/private/tmp/claude-501/-Users-jhogan/1ed91d06-b922-4d48-b237-a09bdb291c5f/scratchpad`). It was not re-run.

```text
4687db8
===== RED (unchanged code) topdir=confluent-connect-zos
PREFLIGHT rc=1
  [FAIL] Connect tarball — missing confluent-connect-zos/bin/connect-distributed.sh confluent-connect-zos/bin/kafka-run-class.sh confluent-connect-zos/config/; is connect_tarball_topdir right for this build?
BUILD rc=2 out=.../red-confluent-connect-zos/build-z1u575k1/out/zos-test
  failed: [zos-test -> localhost] (item=bin/connect-distributed.sh) => {... "stat": {"exists": false}}
  failed: [zos-test -> localhost] (item=bin/kafka-run-class.sh) => {... "stat": {"exists": false}}
  failed: [zos-test -> localhost] (item=config) => {... "stat": {"exists": false}}
exit=1
===== RED (unchanged code) topdir=confluent-connect-8.1.0-zOS
PREFLIGHT rc=1
  [FAIL] Connect tarball — missing confluent-connect-8.1.0-zOS/bin/connect-distributed.sh confluent-connect-8.1.0-zOS/bin/kafka-run-class.sh confluent-connect-8.1.0-zOS/config/; is connect_tarball_topdir right for this build?
BUILD rc=2 ...
  failed: ... (item=bin/connect-distributed.sh) ... (item=bin/kafka-run-class.sh) ... (item=config) ... "exists": false
exit=1
```

Baseline suite on unchanged main: `156 passed in 137.58s` (`$S/mqcmp/baseline-pytest.log`).

## Verification 2: GREEN after Task 1, against the real tarball

Real tarball: sha256 `b45874cb96dabb88cff66007cd61f2d0776c48f673118eabfeb4e381e8fca330`, checked again before vendoring. Log: `$S/realtarball/green-20261127141950.log`:

```text
4687db8
===== GREEN (Task 1 tree, uncommitted) topdir=confluent-connect-8.1.0-zOS
PREFLIGHT rc=0
  [ ok ] Connect tarball — confluent-connect-8.1.0-zOS.tar.gz has confluent-connect-8.1.0-zOS/bin/ and etc/kafka/
BUILD rc=0 out=.../realtarball/green-20261127141950/build-ea7ugvb6/out/zos-test
  RECAP zos-test                   : ok=26   changed=12   unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
  bundle: 1615 entries, format=ustar
  confluent-connect-8.1.0-zOS/bin/kafka-run-class mode=755 shebang=#!/usr/lpp/IBM/foz/v1r1/bin/bash
  confluent-connect-8.1.0-zOS/bin/connect-distributed mode=755 shebang=#!/usr/lpp/IBM/foz/v1r1/bin/bash
exit=0
```

Gates. Each was proven to fail on known-bad input first:

- **Shebang/launcher gate** (`$S/mqcmp/gate_shebangs.sh`):
  - RED log: `launcher lines at 755 with z/OS bash: 0`, 5 FAIL lines, `GATE FAIL`, rc=1.
  - GREEN log: `launcher lines at 755 with z/OS bash: 2`, `GATE PASS`, rc=0.
- **Bundle entries vs. the real listing** (`$S/mqcmp/count_bundle.py`, `python -I`, names compared one by one):
  - With the wrong topdir: `under confluent-connect-zos/: 0`, `MISMATCH`, rc=1.
  - With the real topdir:

    ```text
    bundle members: 1615
    under confluent-connect-8.1.0-zOS/: 1610
    real listing entries: 1610
    not under topdir: ['plugins', 'plugins/confluentinc-kafka-connect-ibmmq-zos-12.1.1', '.../lib', '.../lib/kafka-connect-ibmmq-zos.jar', '.../manifest.json']
    in real, not in bundle: 0 []
    in bundle, not in real: 0 []
    members with pax headers: 0
    MATCH
    ```

    count_bundle rc=0. The 5 extra bundle members are the fake connector zip's `plugins/` tree.

One earlier GREEN attempt (`green-20261127141917`) was killed right after launch, because it could not capture its exit code. Its log is empty. It was re-run under `$S/mqcmp/run_green.sh`, which records `exit=`.

## Verification 3: README commands (Task 3 tree, real output)

```text
+ python -m pytest tests -v -p no:cacheprovider
collecting ... collected 188 items
======================= 188 passed in 152.32s (0:02:32) ========================
+ ansible-playbook site.yml -i tests/fixtures/inventory.test.yml -e @tests/fixtures/inputs.test.yml --syntax-check
playbook: site.yml
syntax rc=0
+ ansible-lint site.yml tasks vars
Passed: 0 failure(s), 0 warning(s) in 8 files processed of 10 encountered. Profile 'shared' was required, but 'production' profile passed.
ansible-lint rc=0
+ $S/mqkit-venv/bin/shellcheck preflight.sh tests/fixtures/bin/ssh
shellcheck rc=0
```

- **ShellCheck 0.11.0** (scratch venv) prints nothing on success, so it was proven on a known-bad script (`$S/mqcmp/shellcheck-knownbad.sh`). It printed SC2164 and SC2086 and exited rc=1.
- **Suite counts per stage:** Task 1 161 passed, Task 2 184 passed, Task 3 188 passed. All had 0 failed and 0 skipped.

## Verification 4: zos_lint on the revised guide, and the corrected guide

```text
+ python tools/zos_lint.py tests/fixtures/guide-revised
J1 tests/fixtures/guide-revised/KAFCONN.jcl:3 JCL line longer than 71 columns: 74 columns
J5 tests/fixtures/guide-revised/KAFCONN.jcl:3 apostrophe-enclosed value split wrongly (...): PARM: value line ends in column 74, not 71
J1 tests/fixtures/guide-revised/KAFCONN.jcl:9 JCL line longer than 71 columns: 72 columns
J1 tests/fixtures/guide-revised/KAFCONN.jcl:11 JCL line longer than 71 columns: 72 columns
P6 tests/fixtures/guide-revised/connect-distributed.properties:9  ...: ssl.truststore.location=safkeyringjce://KAFUSER/KafkaRing
P6 tests/fixtures/guide-revised/connect-distributed.properties:18 ...: producer.ssl.truststore.location=safkeyringjce://KAFUSER/KafkaRing
P6 tests/fixtures/guide-revised/connect-distributed.properties:26 ...: consumer.ssl.truststore.location=safkeyringjce://KAFUSER/KafkaRing
P6 tests/fixtures/guide-revised/connect-distributed.properties:35 ...: confluent.topic.ssl.truststore.location=safkeyringjce://KAFUSER/KafkaRing
P4 tests/fixtures/guide-revised/connect-distributed.properties:0 distributed worker is missing a required property: listeners
P4 tests/fixtures/guide-revised/connect-distributed.properties:0 distributed worker is missing a required property: confluent.license
E6 tests/fixtures/guide-revised/connect.env:7 STDENV sets a variable that is ignored or harmful here: LOG4J_CONFIGURATION_FILE (Log4j reads it, but bin/connect-distributed sets -Dlog4j2.configurationFile when KAFKA_LOG4J_OPTS is unset, and Log4j ranks that system property above the environment variable; set KAFKA_LOG4J_OPTS)
E9 tests/fixtures/guide-revised/connect.env:0 STDENV is missing a required variable: PATH
E9 tests/fixtures/guide-revised/connect.env:0 STDENV is missing a required variable: KAFKA_LOG4J_OPTS
E9 tests/fixtures/guide-revised/connect.env:0 STDENV is missing a required variable: LOG_DIR
C4 tests/fixtures/guide-revised/mq-sink-connector.json:0 connector config is missing a required key: mq.hostname or mq.connection.list (...)
zos_lint: 7 file(s) checked, 15 finding(s)
```

- **Revised guide:** exactly the interfaces table: P4x2, P6x4, E6, E9x3, J1x3, J5, C4x1. That is 15 findings over 7 files, with no difference from the table.
- **Original guide:** `zos_lint: 7 file(s) checked, 102 finding(s)`. It was 101 under the pre-change rules. The only change is `+1 P4 confluent.license`: its connector JSON stops at C1 (wrapper), so C4/C5 never evaluate. The README reports both rule sets.
- **Corrected guide** (`test_guide.py -s`): `extracted 8, checked 8, findings 0`. Its 3 tests passed.
- **Byte checks:**
  - The guide's PROC block is byte-identical to a column-generated reference.
  - The guide has 0 tabs and 0 lines with trailing blanks.
  - The guide-revised fixtures are byte-identical to `$S/mqcmp/guide-rev` (`cmp`). KAFCONN.jcl lines 3/9/11 are 74/72/72 columns.

## Verification 5: mutation sweep

- **Harness:** `$S/mqcmp/mutate_mq.py`. Run dir: `$S/mut-mq/run-20261127145601`, log `$S/mut-mq/run-20261127145601.log`, plus `results.json` and `manifest-{before,after}.json`. It ran detached with nohup, at most 4 copies in parallel, one log per mutant, each with its own `--basetemp`.
- **Each copy:** `scenarios/mq-quickstart` (with `collections/`), the repo-root `tests/ansible/` and the repo-root `ansible/`.
- **Each mutant:** one exact-string replacement whose anchor must occur exactly once. A pre-check confirmed all 27 anchors occur once and the abort anchor zero times.
- **RED means:** pytest rc=1, `--co` collected count equal to the control's, and every intended test id among the FAILED/ERROR ids.

**Harness proof:**

- `ABORT-missing-anchor` gave `HARNESS ERROR: anchor occurs 0 times in tools/zos_lint.py`. It was not run, and does not count as a pass.
- `CONTROL`: `rc 0, collected 188, 188 passed in 142.55s`.
- The first sweep attempt (`run-20261127145304`) stopped itself on a red control: `HARNESS ERROR: control is not green ... test_register_*`. The cause was `the role 'cp_connect' was not found`, because the copy lacked the repo-root `ansible/` that `roles_path = ../../ansible/roles` needs. The copy was fixed and the sweep re-run from scratch.

**Manifest:** `manifest before: 80 files` / `manifest after: 80 files, identical=True`. The excluded directories are collections/, out/, .ansible/, __pycache__/ and .pytest_cache/.

| mutant | rc | collected | intended failing test ids (+ other failures) | verdict |
|---|---|---|---|---|
| M1 derived.yml `bin/kafka-run-class` -> `.sh` | 1 | 188 | test_every_tarball_path_the_kit_references_is_in_the_real_layout; test_bundle_keeps_exec_bits_shebangs_and_binary_jars (+29) | RED |
| M2 `confluent.license` back in mq_source_config | 1 | 188 | test_connector_bodies_carry_no_license_or_credentials[cp]; [cc]; test_rest_api::test_register_presents_the_controller_certificate (+27) | RED |
| M3 P6 regex never matches | 1 | 188 | test_revised_defect_1_safkeyring_truststore_location; test_rule_fires_on_synthetic_bad_input[P6]; test_revised_guide_fires_exactly_the_expected_rules[connect-distributed.properties] (+1) | RED |
| M4 sink-hostname check dropped | 1 | 188 | test_revised_defect_4_sink_has_no_mq_hostname; test_sink_needs_mq_hostname_or_connection_list[neither]; exact set [mq-sink-connector.json] (+1) | RED |
| M5 guide connect.env re-adds LOG4J_CONFIGURATION_FILE | 1 | 188 | test_guide::test_corrected_guide_lints_clean | RED |
| M6 guide PROC: extra blank before PARM continuation | 1 | 188 | test_guide::test_corrected_guide_lints_clean | RED |
| M7 RACFRING DEFPROF step removed | 1 | 188 | test_racfring_defines_the_listring_profile_in_its_own_step | RED |
| M8 preflight launcher check becomes a prefix match | 1 | 188 | test_tarball_with_the_apache_layout_fails | RED |
| M9 kind_of() loses LAUNCHERS | 1 | 188 | test_s2_fires_on_confluent_zos_launcher[bin/connect-distributed]; [bin/kafka-run-class]; test_rendered_output_is_clean | RED |
| M10 `confluent.license` out of WORKER_REQUIRED | 1 | 188 | test_revised_defect_5_no_license_in_the_worker; test_revised_guide_has_15_findings_over_7_files | RED |
| M11 `confluent.topic.bootstrap.servers` back in CONNECTOR_REQUIRED | 1 | 188 | exact set [mq-source-connector.json] (+35) | RED |
| M12 C5 disabled | 1 | 188 | test_rule_fires_on_synthetic_bad_input[C5_0]; [C5_1]; [C5_2] | RED |
| M13 E6 LOG4J reason reverted to generic text | 1 | 188 | test_revised_defect_6_log4j_configuration_file_is_outranked | RED |
| M14 worker template loses the confluent.topic. props_block | 1 | 188 | test_worker_carries_the_license_and_its_mtls_client; test_backslash_in_a_secret_survives_properties_parsing; test_cc_target_keeps_the_api_key_path | RED |
| M15 no backslash doubling on the confluent.license line | 1 | 188 | test_backslash_in_a_secret_survives_properties_parsing | RED |
| M16 guide loses `racdcert.tso` lint marker | 1 | 188 | test_every_marked_block_is_extracted; test_corrected_guide_lints_clean | RED |
| M17 one hex digit of the guide's recorded sha256 | 1 | 188 | test_header_records_the_source_pdf_sha256 | RED |
| M18 inputs.example.yml topdir -> confluent-connect-zos | 1 | 188 | test_top_directory_matches_the_real_archive | RED |
| M19 fake tarball invents bin/*.sh launchers | 1 | 188 | test_fake_tarball_launchers_are_the_real_ones (+1) | RED |
| M20 J1 threshold 71 -> 74 | 1 | 188 | test_revised_defect_2_proc_breaks_column_71; exact set [KAFCONN.jcl] (+1) | RED |
| M21 PATH out of STDENV_REQUIRED | 1 | 188 | test_revised_guide_has_15_findings_over_7_files | RED |
| M22 sink check accepts only mq.hostname | 1 | 188 | test_sink_needs_mq_hostname_or_connection_list[connection-list] | RED |
| M23 J7 fires on every RACDCERT ADD | 1 | 188 | exact set [racdcert.tso] (+29) | RED |
| M24 S2 fires on every script | 1 | 188 | exact set [start-connect.sh] (+31) | RED |
| M25 start script execs `bin/connect-distributed.sh` | 1 | 188 | test_every_tarball_path_the_kit_references_is_in_the_real_layout | RED |
| M26 preflight checks `config/` instead of `etc/kafka/` | 1 | 188 | test_tarball_with_the_apache_layout_fails; test_every_tarball_path... (+46) | RED |
| M27 `confluent.license=` line removed from the worker | 1 | 188 | test_worker_carries_the_license_and_its_mtls_client (+28) | RED |

`DEFECTS/ERRORS: none`. Every mutant went RED in its intended test, so no test had to be fixed.

**Follow-up mutant M28** (`$S/mut-mq/run-m28-20261127152123`, after commit 3):

- **Why:** M7 fails the RACFRING test at its first assertion, so the gate-text assertion was never exercised on its own.
- **Mutation:** M28 reverts the gate text in `vars/derived.yml` (drops " (profile defined if absent)").
- **Result:**
  - ABORT proof: aborts as expected.
  - CONTROL: rc 0, 188 collected.
  - M28: rc 1, 188 collected, `1 failed, 187 passed`, failing `test_racfring_defines_the_listring_profile_in_its_own_step`. Verdict RED.
  - Manifest: `80 files, identical=True`.

This change has 28 mutants in all. The committed README says "27 more", which describes the main sweep. M28 came later and was not written back, to avoid a 4th commit.

Other changed tests are covered as follows:

- test_rest_api's register assertion: M2.
- The cc-test changes: M14.

After the sweep, `git status --porcelain` showed only this task's intended files.

## Verification 6

No GSD regression-gate result was used as evidence. Every suite result above comes from a run made here, pasted from its log.

## Workstream D verdict: CONFIRMED, so RACFRING changed

WebFetch was not available to this executor, so the pages were fetched with `curl` (generic UA, no user data):

- **PERMIT** (z/OS 3.1): "profile-name-1 Specifies the name of an existing discrete or generic profile whose access list you want to modify."
  https://www.ibm.com/docs/en/zos/3.1.0?topic=syntax-permit-maintain-resource-access-lists
- **ICH06004I** (z/OS 3.1 and 2.5): "ICH06004I profile-name NOT DEFINED TO RACF ... The specified profile name is not defined to RACF ... System action: Command processing stops."
  - https://www.ibm.com/docs/en/zos/3.1.0?topic=messages-ich06004i
  - https://www.ibm.com/docs/en/zos/2.5.0?topic=messages-ich06004i
- **TSO/E, Writing JCL for command execution:** "If a command, program or REXX exec being processed by IKJEFT1B returns a non-zero return code to IKJEFT1B, IKJEFT1B saves this return code in register 15 and then terminates."
  https://www.ibm.com/docs/api/v1/content/SSLTBW_3.1.0/com.ibm.zos.v3r1.ikjb400/xtmpjcl.htm
- **ICH10102I:** "profile-name ALREADY DEFINED TO CLASS class-name ... Command processing continues with the next profile name."
  https://www.ibm.com/docs/api/v1/content/SSLTBW_3.1.0/com.ibm.zos.v3r1.icha600/gk00191.htm
- **Return codes from RACF commands:** RC 4 is "user error ... attempted to continue"; RC 8 is "user error ... terminated processing".
  https://www.ibm.com/docs/api/v1/content/SSLTBW_3.1.0/com.ibm.zos.v3r1.icha400/retcdes.htm
  IBM does not state which of these an already-defined RDEFINE returns. The JCL comment therefore says "non-zero with ICH10102I", not "RC 8".
- **Failed attempts:**
  - Two attempts got HTTP 403 with a Mozilla-style UA: `.../docs/en/zos/3.1.0?topic=messages-ich06004i` and `.../docs/api/v1/content/SSLTBW_3.1.0/com.ibm.zos.v3r1.icha400/ich06004i.htm`.
  - The z/OS lifecycle pages could not be used for the V2R4 end-of-service date: the search page renders in JavaScript, and `support/pages/zos-support-lifecycle` returned 404.

RACFRING now has a `DEFPROF` IKJEFT1B step:

- It holds one command, `RDEFINE FACILITY IRR.DIGTCERT.LISTRING UACC(NONE)`.
- It runs before the TSO step, which has no `COND=`.
- Its comments are uppercase and within 71 columns. The rendered job lints clean.

The gate text says "(profile defined if absent)". The render test was RED first: `AssertionError: ['//TSO      EXEC PGM=IKJEFT1B']`, a single step.

## TDD evidence (RED for the right reason, then GREEN)

- **Task 1 RED** (tests only): `67 failed, 83 passed, 11 errors`.
  - test_layout named every stale path: `absent from layout.txt: ['bin/connect-distributed.sh (preflight.sh)', ... 'config (tasks/build.yml)', 'config/ (preflight.sh)']`.
  - The topdir test: `'confluent-connect-zos' != 'confluent-connect-8.1.0-zOS'`.
  - S2 on the vendored launchers: `linter did not examine .../confluent-zos/bin/connect-distributed`. This is the kind_of() skip.
  - Preflight: `[FAIL] Connect tarball — missing confluent-connect-8.1.0-zOS/bin/connect-distributed.sh ... config/`.
  - The Apache-layout test: preflight *accepted* it (`[ ok ] Connect tarball — apache-layout.tar.gz has .../bin and config/`).
  - The build: the layout assert failed on `bin/connect-distributed.sh` and `config`.
  - GREEN: 161 passed.
- **Task 2 RED:** `20 failed, 164 passed`.
  - `fired ['P4'], expected ['P4', 'P6']`.
  - `assert (7, 11) == (7, 15)`.
  - C4 detail `confluent.topic.bootstrap.servers` instead of the hostname message.
  - `'C5' in {'C3', 'C4'}`.
  - E6 detail lacking `KAFKA_LOG4J_OPTS`.
  - Worker without `confluent.license=`.
  - Bodies carrying `['confluent.license', 'confluent.topic.bootstrap.servers', ...]`.
  - GREEN: 184 passed. It was run again after a cosmetic template reorder: 184 passed.
- **Task 3 RED:**
  - The RACFRING test: one IKJEFT1B step.
  - test_guide: `FileNotFoundError ... connect-on-z-quickstart-corrected.md` (3 failed).
  - GREEN: 188 passed.

## Deviations from the plan

Deviations the plan already listed:

1. **kind_of() lints the extensionless launchers** (`LAUNCHERS = ("connect-distributed", "kafka-run-class")`). Without it the build lint and `test_rendered_output_is_clean` would skip the real launchers silently: 11 checked would drop to 9. M9 proves the tests catch the change.
2. **The corrected guide marks 8 lint blocks, not 7.** The extra one is `connect-log4j2.yaml`, so L1 covers the guide's YAML. The fallback (7, with L1 coverage given up) was not needed.
3. **The revised guide has 15 findings under the new rules (11 under the old).** The README reports both, with the rule set for each. The original guide's count also moves, from 101 to 102 (+P4 `confluent.license`). This is measured above and stated in the README.
4. **Three commits, one per task**, not one per workstream.
5. **The PDF and corrected guide live in `scenarios/mq-quickstart/reference/`**, not the repo-root `reference/`.
6. **All README edits are in commit 3**, including workstream B's bullets.

Executor deviations, each a necessary consequence or a forced choice:

7. **The vendored launchers are committed as 100755, not 0644.** The permission system denied the chmod twice, once inside a compound command and once on its own. A deliberate block was not worked around. The tests do not depend on the on-disk mode: `build_fake_archives()` stores both launchers in the fake tarball at mode 0o644 explicitly. The upstream fixtures are 100644, so this is a cosmetic inconsistency. Fix with `git update-index --chmod=-x` if wanted. **Resolved after merge, in 5572887:** the user ran `chmod -x` on both files, and the commit is a mode change only (100755 => 100644, 0 lines changed). The suite gave `189 passed in 146.33s`.
8. **The RACFRING comment says "non-zero with ICH10102I", not "RC 8".** IBM documents the message, not its return code (see D above).
9. **RACFRING gained a reviewer comment about generic profiles.** If a generic FACILITY profile already covers `IRR.DIGTCERT.LISTRING`, delete DEFPROF and permit the generic profile with GENERIC. A discrete profile with UACC(NONE) would override the generic one and could cut off other users. ICH06004I's own note says a PERMIT without GENERIC fails on a fully qualified generic profile. This is comment-only, no behavior change. The corrected guide says the same.
10. **Message and detail formats.**
    - The P6 message adds "keep keystores in files". The rule also fires on `ssl.keystore.location`, where "trust the ring" alone would be wrong advice.
    - E6 detail is `NAME (reason)`.
    - The C4 sink detail is `mq.hostname or mq.connection.list (the IBM MQ Sink config reference requires one and makes no exception for bindings)`. The docs say "must be specified" and do not mention bindings, so the detail does not claim "even in bindings mode".
11. **Worker template order.** The `confluent.topic.` props_block comes before `confluent.topic.bootstrap.servers` and `replication.factor`. The `-}}` whitespace strip would otherwise glue the block to the next section header. Property order has no effect.
12. **Format changes in the corrected guide.**
    - The connector JSON moved out of `curl --data '...'` into its own lint-marked blocks; curl reads it with `--data @file`.
    - Because trust now sits in `KAFKA_OPTS` (item 1), the Confluent Cloud note also tells CC readers to drop the two `-Djavax.net.ssl.trustStore*` flags, unless the ring also holds CC's CA.
13. **Mutation sweep.**
    - Mutants M18-M28 were added beyond the plan's M1-M17. M28, the gate text, ran in a follow-up run. They cover the new tests the plan's list did not reach:
      - the topdir test and the fake-launcher test
      - the J1, E9 and sink-hostname-only variants
      - the exact-empty sets for racdcert.tso and start-connect.sh
      - the start-script path, the preflight `config/` check, and the license line
    - The harness copy also includes the repo-root `ansible/`. The first sweep's control went RED because the copy lacked it, so `cp_connect` (`roles_path = ../../ansible/roles`) was missing. That was a harness environment gap, and the harness's own control gate stopped that sweep.
14. **README edited during the first sweep.** README.md was edited and reverted to the exact prior bytes (sha256 confirmed against the before-manifest) at about 19:53-19:54 UTC, while the first, later-aborted sweep was running. The edit was reapplied only after that sweep exited. The clean sweep that produced the table above ran with no edits under `scenarios/mq-quickstart`.
15. **The real-tarball green build dir was not deleted** (`$S/realtarball/green-20261127141950/`, about 1.1 GB plus the unpacked tree). `rm -rf` was denied by the permission system. The log is kept.

## Known stubs

None. The `YOUR_*` placeholders in `reference/connect-on-z-quickstart-corrected.md` are the guide's own reader placeholders, as in the PDF.

## Threat flags

None beyond the plan's register:

- T-jcd-01 is mitigated by C5, plus the cp/cc no-secrets test and the test_rest_api body assertion.
- T-jcd-02: tarball sha256 checked again, per-file sha256 recorded, headers intact.
- T-jcd-04: UACC(NONE), the job stays gated, with the generic-profile caveat added.
- T-jcd-05: the sha256 manifests compare identical (see V5).
- T-jcd-06: the corrected guide sets `listeners=https` with `ssl.client.auth=required` and says there is no REST RBAC.

## Surfaced, not done

- **ShellCheck** is not on the system PATH. This run used ShellCheck 0.11.0 from the scratch venv (`$S/mqkit-venv/bin/shellcheck`).
- **zos_lint skips an explicitly named file of unknown kind silently.** A future hardening could exit 2.
- **fsi-dsp CI does not run the mq-quickstart tests.**
- **Bump the cflt-ai submodule pointer after merge.**
- **Push and PR** to 8BitTacoSupreme/fsi-dsp main only on the user's word.
- **`config.storage.partitions=1`** in the revised (and therefore the corrected) guide's worker config. It looks like it is not a Connect worker property: the kit's template omits it and says the config topic has no partitions setting. It was left in because it is outside spec F items 1-12. Not verified against Kafka source here.
- **log4j2 encoding conflict.** The revised guide's EBCDIC note says to convert log4j2 configuration files to IBM-1047. The kit uploads `connect-log4j2.yaml` as ISO8859-1 (`tasks/install.yml`: "read as bytes by log4j2 in the JVM"). The note was left unchanged because it is outside items 1-12. One of them is wrong. Unverified without z/OS.
- **README claim not re-checked:** "Exactly-once on the MQ source needs connector 13.x" (Delivery semantics). Confluent's current source overview gives the EOS conditions (`exactly.once.source.support`, `state.topic.name`, one task) but no minimum version. The corrected guide avoids the version claim.
- **"IBM no longer services V2R4"** comes from the approved spec. IBM's lifecycle page was not fetched successfully (see D), so the README and guide state it without a re-fetched IBM citation. The guide says so.
- **README assets.** The Assets table does not list the two new reference files; they are linked from the new "revised guide" section. The RACFRING asset row still reads "LISTRING permit". Both were left alone per "touch nothing else".
- **Not verifiable here:**
  - anything on z/OS
  - whether the z/OS build applies the centralized license at runtime
  - the sink 2.1.2 validator and `mq.hostname`
  - the RACF jobs themselves
- **Workstream G** (the Confluent docs feedback draft) was out of scope and not touched.

## Orchestrator verification and follow-up commit

The orchestrator re-ran these on the committed tree, independently of the executor:

- **Full suite on 7e90bb1:** `188 passed in 149.75s`.
- **Real tarball on 7e90bb1** (`realtarball_check.py`, tarball sha256 re-checked; `$S/realtarball/final-20261127152845`):
  - `PREFLIGHT rc=0`, `[ ok ] Connect tarball`
  - `BUILD rc=0`, `ok=26 changed=12 failed=0`
  - `bundle: 1615 entries, format=ustar`
  - both launchers `mode=755 shebang=#!/usr/lpp/IBM/foz/v1r1/bin/bash`
  - `exit=0`

  The executor's V2 green ran on the Task 1 tree; this run covers Tasks 2 and 3 too.
- **Mutation results:** `results.json` for both sweeps matches the V5 table (27 + M28 RED, control GREEN, 188 collected). The M3 log shows real assertion failures (`fired ['P4'], expected ['P4', 'P6']`), not collection errors.

**Defect found in review, fixed in 31c654d.**

- The corrected guide's prose said to run the LISTRING `RDEFINE` in its own IKJEFT1B step, but its `racdcert.tso` block listed the `RDEFINE` among the other commands.
- Where the profile already exists, which is common because other started tasks use key rings, the `RDEFINE` ends non-zero and IKJEFT1B ends the step. The `PERMIT` and refreshes never run.
- The kit's RACFRING job was already correct; only the guide was wrong.

The fix:

- The `RDEFINE` is now a block of its own (job step 1), ahead of `racdcert.tso` (job step 2, no `COND=`).
- New test `test_guide.py::test_listring_profile_is_defined_in_its_own_step`. RED first: `assert 'RDEFINE' not in 'RACDCERT CE...ITY) REFRESH'`.
- Mutation check in scratch copies (`$S/mut-guide`):
  - The missing-anchor case aborts.
  - The control passes: 4 passed.
  - Each of these fails exactly that test (`1 failed, 3 passed`): RDEFINE put back in the block, the block removed, the block moved after `racdcert.tso`.
  - The repo files' sha256 is unchanged by the sweep.
- The README now says 189 tests and 31 more mutants (M1-M28 plus these 3), and its `test_guide.py` description includes the new test.
- **Full suite after the fix:** `189 passed in 153.05s`. `git status` is clean apart from the pre-existing untracked files and this directory.

**User-requested follow-up, ff1e868 (docs only).** This records the generic-profile lockout risk of RACFRING's DEFPROF step as a pre-flight consideration. Neither the README nor the guide had a gotchas list, and git history shows mq-quickstart never had one.

- **README:** a new "Pre-flight considerations" section under Steps, linked from the RACF row.
- **Guide:** a Section 1 prerequisite, and in Section 4, Step 1:
  - the `RLIST FACILITY IRR.DIGTCERT.LISTRING` checks, plain and `GENERIC`
  - what to do in each case
- **Sources:** the IBM z/OS 3.1 RLIST page. On `GENERIC`: "the generic profile that most closely matches a resource name" and "RACF ignores a discrete profile". The plain form lists the discrete profile, else the best-fit generic.
- **Left out:** `RDEFINE … FROM()` as an alternative remedy. What it copies (UACC in particular) was not confirmed.
- **Tests:** `test_guide.py` 4 passed (`extracted 8, checked 8, findings 0`). No test reads the README.

**User-requested follow-up, 82789ee.** The same check is now on the RACFRING line of `gates.txt`, which the security team works from and the stage play prints. The line in `vars/derived.yml` now ends "(profile defined if absent; if only a generic profile covers it today, delete step DEFPROF first, see the job comments)".

- **Test first:** `test_racfring_defines_the_listring_profile_in_its_own_step` was changed to pin the new line, and failed against the old text ("1 failed, 31 deselected"; gates.txt still ended "(profile defined if absent)"). After the change: 1 passed.
- **Full suite:** `189 passed in 148.54s`. ansible-lint: 0 failures in 8 files. `--syntax-check` passed.

**Correction, d5c53e1.** 82789ee named only half the fix. Step TSO's PERMIT names the discrete profile, so with DEFPROF deleted it fails (ICH06004I), and IKJEFT1B ends the step before the RACLIST refreshes. A side agent caught this. The line now ends "delete step DEFPROF and change the PERMIT to name that generic profile, with GENERIC; see the job comments)", which matches the README and the job comments.

- **Test first:** the pinned line was updated and failed against the half-fix text ("1 failed, 31 deselected"). After the change: `189 passed in 147.41s`. ansible-lint: 0 failures. `--syntax-check` passed.

## Self-Check: PASSED

- **Files:** all 11 created files checked exist (FOUND), including the two tests, the confluent-zos fixtures, the guide-revised KAFCONN.jcl and README, both reference files, and this SUMMARY.
- **Commits:** 34781d4, 5e1a8db and 7e90bb1 are FOUND in `git log --all`.
- **Plan artifacts (`contains` checks):**
  - layout.txt has `confluent-connect-8.1.0-zOS/bin/kafka-run-class`.
  - The confluent-zos README has the tarball sha256.
  - zos_lint has `"P6"`.
  - The worker template has `confluent.license=` and `props_block(kafka_client_security, 'confluent.topic.')`.
  - The corrected guide has `<!-- lint: KAFCONN.jcl -->`.
  - connectors.yml has 2 `config: "{{ mq_(source|sink)_config }}"` lines.
- **Docs:** this SUMMARY, STATE.md and the PLAN are not committed; the orchestrator owns the docs commit. ROADMAP.md was not touched.
