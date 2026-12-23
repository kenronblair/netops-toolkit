import json
import logging
import sys
from pathlib import Path

import yaml



def check_compliance(device):
    violations = []

    if device["management_vlan"] != 99:
        violations.append("Incorrect VLAN")

    if not device["ssh"]:
        violations.append("SSH disabled")

    if device["telnet"]:
        violations.append("Telnet enabled")

    return violations

def validate_device(device):
    invalid_fields = []
    required_fields = ["hostname", "management_vlan", "ssh", "telnet"]

    for field in required_fields:
        if field not in device:
            invalid_fields.append(field)

    if "hostname" in device and not isinstance(device["hostname"], str):
        invalid_fields.append("hostname must be a string")
    elif "hostname" in device and not device["hostname"]:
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
        with open(filename, "r") as f:
            return json.load(f)

    if extension in (".yaml", ".yml"):
        with open(filename, "r") as f:
            return yaml.safe_load(f)

    raise ValueError(f"Unsupported file extension: {extension}")

def main():
    file_handler = logging.FileHandler("inventory.log", mode="a")
    file_handler.setLevel(logging.DEBUG)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[file_handler, console_handler]
    )

    if len(sys.argv) != 2:
        print(f"Usage: {Path(sys.argv[0]).name} <inventory-file>")
        sys.exit(1)

    inventory_file = sys.argv[1]
    try:
        logging.debug(f"Attempting to load inventory from {inventory_file}")
        devices = load_inventory(inventory_file)
        logging.info(f"Loaded {len(devices)} devices from {inventory_file}")
    except FileNotFoundError as e:
        logging.critical(f"Inventory file not found: {e}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        logging.critical(f"Invalid JSON in {inventory_file}: {e}")
        sys.exit(1)
    except yaml.YAMLError as e:
        logging.critical(f"Invalid YAML in {inventory_file}: {e}")
        sys.exit(1)
    except ValueError as e:
        logging.error(f"Error: {e}")
        sys.exit(1)

    passed = 0
    failed = 0
    errors = 0
    total = 0

    for device in devices:
        total += 1
        invalid_fields = validate_device(device)

        if invalid_fields:
            logging.error(f"Device {device.get('hostname', 'Unknown')} has invalid fields: {invalid_fields}")
            errors += 1
            continue

        violations = check_compliance(device)

        if violations:
            logging.warning(f"Device {device['hostname']} is non-compliant: {violations}")
            failed += 1
        else:
            logging.info(f"Device {device['hostname']} is compliant")
            passed += 1

    logging.info(f"Summary: Total devices: {total}, Passed: {passed}, Failed: {failed}, Errors: {errors}")

if __name__ == "__main__":
    main()