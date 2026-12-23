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
- **1** is returned for incorrect argument counts, unsupported extensions, missing files and JSON or YAML parsing errors.

The loader expects a list of mappings. It does not yet validate the document structure before processing records.

Part of [KenronTech Corp, Project 12](https://github.com/kenronblair/network-engineering-portfolio/tree/main/kenrontech-corp#roadmap).
