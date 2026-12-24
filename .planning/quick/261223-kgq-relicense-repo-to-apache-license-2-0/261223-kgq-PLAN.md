# Quick Task 261223-kgq: Relicense repo to Apache License 2.0

**Base:** personal/main (f64ad86). **Branch:** chore/relicense-apache-2.0

## Tasks

1. Replace `LICENSE` (Source Available Community License v1.0, added in 22f1c78) with the
   verbatim Apache-2.0 text from apache.org.
2. Change the README license section from "Proprietary" to Apache-2.0. Keep GoodLabs Studio as
   the copyright holder.

## Verify

- `shasum -a 256 LICENSE` is `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`
- No "Proprietary" in `README.md`; no source-available wording in tracked files outside `.planning`
