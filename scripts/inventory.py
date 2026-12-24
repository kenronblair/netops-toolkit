import argparse
import csv
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import yaml


DEFAULT_POLICY = Path(__file__).resolve().parents[1] / "policy.yaml"


def load_policy(path):
    with open(path, encoding="utf-8") as stream:
        policy = yaml.safe_load(stream)
    if not isinstance(policy, dict) or set(policy) != {"management_vlan", "ssh", "telnet"}:
        raise ValueError("Policy requires exactly management_vlan, ssh and telnet")
    errors = validate_device(dict(policy, hostname="policy"))
    if errors:
        raise ValueError("Invalid policy: " + ", ".join(errors))
    return policy


def check_compliance(device, policy=None):
    if policy is None:
        policy = load_policy(DEFAULT_POLICY)

    violations = []

    if device["management_vlan"] != policy["management_vlan"]:
        violations.append("Incorrect VLAN")

    if device["ssh"] != policy["ssh"]:
        violations.append("SSH disabled" if not device["ssh"] else "SSH enabled")

    if device["telnet"] != policy["telnet"]:
        violations.append("Telnet enabled" if device["telnet"] else "Telnet disabled")

    return violations


def validate_device(device):
    if not isinstance(device, dict):
        return ["Device must be a dictionary"]

    invalid_fields = []

    required_fields = ["hostname", "management_vlan", "ssh", "telnet"]

    for field in required_fields:
        if field not in device:
            invalid_fields.append(field)

    if "hostname" in device:
        hostname = device["hostname"]
        if not isinstance(hostname, str):
            invalid_fields.append("hostname must be a string")
        elif not hostname.strip():
            invalid_fields.append("hostname cannot be empty")

    if "management_vlan" in device and type(device["management_vlan"]) is not int:
        invalid_fields.append("management_vlan must be an integer")
    elif "management_vlan" in device and not (1 <= device["management_vlan"] <= 4094):
        invalid_fields.append("management_vlan must be between 1 and 4094")

    if "ssh" in device and type(device["ssh"]) is not bool:
        invalid_fields.append("ssh must be a boolean")
    if "telnet" in device and type(device["telnet"]) is not bool:
        invalid_fields.append("telnet must be a boolean")

    return invalid_fields


def load_inventory(filename):
    extension = Path(filename).suffix.lower()

    if extension == ".json":
        with open(filename, encoding="utf-8") as f:
            devices = json.load(f)
    elif extension in (".yaml", ".yml"):
        with open(filename, encoding="utf-8") as f:
            devices = yaml.safe_load(f)
    else:
        raise ValueError(f"Unsupported file extension: {extension}")

    if not isinstance(devices, list):
        raise ValueError("Inventory must be a list")
    return devices


def evaluate(devices, policy):
    rows = []
    counts = dict(total=len(devices), passed=0, failed=0, errors=0)
    for index, device in enumerate(devices, start=1):
        errors = validate_device(device)
        name = device.get("hostname") if isinstance(device, dict) else None
        hostname = name if isinstance(name, str) and name.strip() else "Unknown"
        label = hostname.replace("\n", "\\n").replace("\r", "\\r")
        if errors:
            status, findings = "errors", errors
            logging.error("Device %s has invalid fields: %s (record %d)", label, errors, index)
        else:
            findings = check_compliance(device, policy)
            if findings:
                status = "failed"
                logging.warning("Device %s is non-compliant: %s", label, findings)
            else:
                status = "passed"
                logging.info("Device %s is compliant", label)
        counts[status] += 1
        row = dict(record=index, hostname=hostname, status=status, findings=findings)
        for field in policy:
            row[field] = device.get(field) if isinstance(device, dict) else None
        rows.append(row)
    return counts, rows


def csv_value(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def write_reports(counts, rows, policy):
    folder = Path("reports")
    folder.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc)
    base = folder / now.strftime("inventory-%Y%m%dT%H%M%S-%fZ")
    report = dict(timestamp=now.isoformat(), policy=policy, summary=counts, devices=rows)
    with base.with_suffix(".json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    fields = ["record", "hostname", "status", "findings", *policy]
    with base.with_suffix(".csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            values = dict(row, findings=" | ".join(row["findings"]))
            writer.writerow({key: csv_value(value) for key, value in values.items()})
    print(f"Reports written to {base}.json and {base}.csv")


class InventoryParser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage()
        self.exit(1, f"Error: {message}\n")


def main():
    parser = InventoryParser(description="Check a local switch inventory against a policy.")
    parser.add_argument("inventory", metavar="inventory-file")
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY, help="YAML policy file")
    parser.add_argument("--reports", action="store_true", help="Write JSON and CSV reports")
    parser.add_argument("--strict", action="store_true", help="Exit 2 on violations or bad records")
    args = parser.parse_args()
    source = args.policy
    try:
        console = logging.StreamHandler()
        console.setLevel(logging.WARNING)
        logging.basicConfig(
            level=logging.DEBUG,
            format="%(asctime)s | %(levelname)s | %(message)s",
            handlers=[logging.FileHandler("inventory.log", encoding="utf-8"), console]
        )
        policy = load_policy(source)
        source = args.inventory
        logging.debug("Attempting to load inventory from %s", source)
        devices = load_inventory(source)
        logging.info("Loaded %s devices from %s", len(devices), source)
        counts, rows = evaluate(devices, policy)
        summary = ("Summary: Total devices: {total}, Passed: {passed}, "
                   "Failed: {failed}, Errors: {errors}").format(**counts)
        logging.info(summary)
        print(summary)
        if args.reports:
            write_reports(counts, rows, policy)
    except json.JSONDecodeError as error:
        logging.critical("Invalid JSON in %s: %s", source, error)
        return 1
    except yaml.YAMLError as error:
        logging.critical("Invalid YAML in %s: %s", source, error)
        return 1
    except (OSError, ValueError) as error:
        logging.error("%s: %s", source, error)
        return 1
    if args.strict and (counts["failed"] or counts["errors"]):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
