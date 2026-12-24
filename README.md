# NetOps Toolkit

A Python CLI that checks JSON and YAML switch inventories against a management policy. It reads local files and makes no connections to live devices.

A switch assigned VLAN 10 fails the VLAN 99 policy. A switch with the string `"99"` has an inventory error. The tool counts those outcomes separately so a bad record cannot pass a compliance check.

## Run the sample

From the repository root on macOS or Linux, using Python 3.13:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/inventory.py inventory/devices.json
python scripts/inventory.py inventory/devices.yaml
```

The [JSON](inventory/devices.json) and [YAML](inventory/devices.yaml) samples contain the same ten simulated switches. Both include deliberate errors and produce the same summary.

```text
Summary: Total devices: 10, Passed: 2, Failed: 2, Errors: 6
```

## Inventory format

Pass one .json, .yaml or .yml file containing a list of device records. Extensions are case-insensitive.

| Required field | Valid input | Policy |
| --- | --- | --- |
| `hostname` | Nonempty string | Identifies the device |
| `management_vlan` | Integer from 1 through 4094, excluding Booleans | 99 |
| `ssh` | Boolean | true |
| `telnet` | Boolean | false |

The [checker](scripts/inventory.py) reports all detected field errors for each invalid record and skips its policy checks. For valid records, it lists every policy violation. Each device contributes to one count.

## Exit codes and limits

- **0** means processing finished. Check the summary for violations and invalid records.
- **1** is returned for incorrect argument counts, unsupported extensions, missing files and JSON or YAML parsing errors, invalid document structure and policy or file errors.
- **2** applies only with `--strict` when processing finishes with violations or invalid records.

The loader rejects a document that is not a list. A bad entry counts as one error and processing continues. Whitespace-only hostnames are invalid. An empty list produces a zero-device summary.

## Logs and reports

The summary goes to standard output. Warnings and errors go to standard error. Each run appends device results and a summary to `inventory.log` in the working directory. Record numbers start at 1 so you can locate entries with missing hostnames.

```bash
python scripts/inventory.py tests/fixtures/mixed_devices.json --reports
python scripts/inventory.py inventory/devices.yaml --policy policy.yaml --strict
```

The [mixed fixture](tests/fixtures/mixed_devices.json) produces 2 passes, 1 policy failure and 6 errors across 9 entries. The second command intentionally exits with code 2 for the sample inventory.

`--reports` writes a timestamped JSON and CSV pair under `reports/`. JSON includes the policy, summary, input values and findings. CSV includes one row per entry. Both files and the log can contain device identifiers. Git ignores them by default.

Copy [policy.yaml](policy.yaml) to set a different management VLAN or required SSH and Telnet states. Supply all three fields with the same types as the inventory. The CLI reads the default policy relative to the script.

## Run the tests

From the repository root with the virtual environment active, run

```bash
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q
```

[Unit tests](tests/test_inventory.py) cover parsing, validation and compliance. [CLI tests](tests/test_cli.py) run the script in temporary directories to verify exit codes, logging, reports and continued processing after malformed records.

Part of [KenronTech Corp, Project 12](https://github.com/kenronblair/network-engineering-portfolio/tree/main/kenrontech-corp#roadmap).
