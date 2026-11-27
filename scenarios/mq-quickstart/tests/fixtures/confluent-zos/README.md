# Confluent Connect on z/OS 8.1.0: vendored launchers and layout

These fixtures come from the real Connect on z/OS tarball, not from Confluent's
documentation page. The page describes `bin/*.sh` scripts, a `config/` directory
and a top directory of `confluent-connect-zos`. The archive has none of these.
The tests build their fake tarball from these files, so the kit is tested
against what Confluent actually ships.

## Source archive

| | |
|---|---|
| URL | https://packages.confluent.io/archive/8.1/confluent-connect-8.1.0-zOS.tar.gz |
| Last-Modified | Mon, 09 Nov 2026 22:50:30 GMT |
| Size | 801,890,847 bytes |
| sha256 | `b45874cb96dabb88cff66007cd61f2d0776c48f673118eabfeb4e381e8fca330` |
| Entries | 1,610 (`tar -tzf`) |

## Vendored files

Both files were extracted from the archive above after its sha256 was checked
again. They are byte-identical to the archive members and have not been edited.

| File | In-archive path | Size | sha256 |
|---|---|---|---|
| `bin/connect-distributed` | `confluent-connect-8.1.0-zOS/bin/connect-distributed` | 2,761 | `dda8ac56c83bd44f7f423285fe1f4a8dd217e6aaa3df73528747db7d3bd4d17a` |
| `bin/kafka-run-class` | `confluent-connect-8.1.0-zOS/bin/kafka-run-class` | 15,892 | `7466a0780e8a671da39efcff8c8b2bc4155bb7dccc6c836a2677987b3b56403a` |

Both are licensed under the Apache License, Version 2.0. Their ASF license
headers (lines 2-15) are kept intact. Both start with `#!/bin/bash`, which z/OS
does not have. `bin/connect-distributed` line 76 runs `bin/kafka-run-class`
through that shebang:

```bash
exec $(dirname $0)/kafka-run-class $EXTRA_ARGS org.apache.kafka.connect.cli.ConnectDistributed "$@"
```

The build therefore rewrites both shebangs.

`tests/conftest.py` stores both files in the fake tarball at mode 0644, so the
bundle test sees the mode the build sets, not one inherited from the fixture.

## layout.txt

`layout.txt` lists the archive paths the kit depends on. Each line was copied
from the real listing. Directories end in `/`, as `tar -tzf` prints them.

The lines were checked against a fresh names-only listing (`tar -tzf`, 1,610
entries). The check needs every line to be an exact line of the listing. It was
first run on a known-bad line (`confluent-connect-8.1.0-zOS/bin/connect-distributed.sh`),
where it failed. On this file it passed with 7 lines checked and 0 missing.

`tests/test_layout.py` collects every tarball path the kit references, from:

- `vars/derived.yml`
- `tasks/build.yml`
- `templates/start-connect.sh.j2`
- `preflight.sh`

It asserts that each path is in `layout.txt`. That catches drift between the kit
and the real archive.

## What stays elsewhere

The apache/kafka 4.1 scripts in `tests/fixtures/upstream/` stay where they are.
The upstream lint tests in `tests/test_lint.py` use them.
