# Revised quickstart guide (2026-11): verbatim excerpts

These seven files are the code blocks of the revised guide, copied verbatim.
The guide's defects are left in on purpose. `tests/test_lint.py` pins the exact
set of rules zos_lint fires on each file.

## Source

| | |
|---|---|
| Title | Confluent Connect on Z with IBM MQ Quickstart (Revised); PDF title `[REVISED PUBLIC] Connect on Z Quickstart` |
| Pages | 9 |
| Size | 317,621 bytes |
| sha256 | `4b1e61c4f643c8c99f776adce530fb757e3b9ba2b72d0f8b8e350ee20f8df823` |
| Committed copy | `reference/connect-on-z-quickstart-revised-2026-11.pdf` |

## How they were extracted

- **Text blocks** come from the PDF's text layer, extracted with poppler's
  `pdftotext` (`-raw` and `-layout`). Each code block was cut out of that text
  as is. Placeholders such as `YOUR_KEYSTORE_PASSWORD` are the guide's own.
- **`KAFCONN.jcl`** needs exact columns, which plain text extraction loses. The
  PROC was rebuilt from page 9's glyph positions (`pdftotext -bbox -f 9 -l 9`):
  - Every word in the PROC carries its x-coordinate.
  - One character width is the width of the `//KAFCONN` token divided by its
    9 characters (5.401 pt). Column 1 is the leftmost `//` (x = 62.27).
  - Each word is placed at column `round((xMin - x0) / width)` on its line.

  The result has lines 3, 9 and 11 at 74, 72 and 72 columns, as the PDF prints
  them.

| File | Bytes | sha256 |
|---|---|---|
| `connect-distributed.properties` | 2,376 | `273d27728fbbe684191925810aed15454a576903d55c4ed42a55cc87b48d0d8d` |
| `connect.env` | 401 | `8e06c4f4d874467e69a218556ee74e579f285fd4d72315a7c9913a232423ac03` |
| `start-connect.sh` | 170 | `079dbe3c7b65da30cf70de19d34e4d6afd176d7347371dae94616e165456a84c` |
| `KAFCONN.jcl` | 592 | `037b0df0f0c75348ae4596b72bac6f1dee9cb719b2372d7610d3234c99d178bd` |
| `racdcert.tso` | 356 | `7b9be8e7ddc3fc02e8882c60267294517cc9c1813081b34b1d050eed12215f12` |
| `mq-source-connector.json` | 436 | `487e696fd33b5ad377305d5aa742e7e6fcfdffc24ec8bf09c138fdebc7b28638` |
| `mq-sink-connector.json` | 426 | `d69df51dc1a2a19561ab33ab73da7bf80c50fc05942b393104ad79eeb9d9a550` |

## Lint result

- **Before this change's rules:** 11 findings over 7 files. That count includes
  two C4 findings for `confluent.topic.bootstrap.servers` on the connectors.
- **With this change's rules:** 15 findings over 7 files. The two connector C4
  findings go, because the license now belongs in the worker. Six findings are
  added:
  - P6 four times: `ssl.truststore.location=safkeyringjce://…` on each client
    prefix
  - P4 for the missing `confluent.license`
  - C4 for a sink with neither `mq.hostname` nor `mq.connection.list`

| File | Rules |
|---|---|
| `connect-distributed.properties` | P4 (`listeners`, `confluent.license`), P6 x4 |
| `connect.env` | E6 (`LOG4J_CONFIGURATION_FILE`), E9 (`PATH`, `KAFKA_LOG4J_OPTS`, `LOG_DIR`) |
| `KAFCONN.jcl` | J1 (lines 3, 9, 11), J5 (line 3) |
| `mq-sink-connector.json` | C4 (`mq.hostname` or `mq.connection.list`) |
| `mq-source-connector.json`, `racdcert.tso`, `start-connect.sh` | none |
