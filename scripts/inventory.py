import json
import sys


passed = 0
failed = 0
errors = 0
total = 0

try:
    with open("inventory/devices.json", "r") as f:
        devices = json.load(f)
except FileNotFoundError:
    print("Error: devices.json file not found")
    sys.exit(1)
except json.JSONDecodeError:
    print("Error: Invalid JSON in devices.json")
    sys.exit(1)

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

for device in devices:
    total += 1
    invalid_fields = validate_device(device)
    
    if invalid_fields:
        print(f"Device {device.get('hostname', 'Unknown')} has invalid fields: {invalid_fields}")
        errors += 1
        continue
    
    violations = check_compliance(device)
    
    if violations:
        print(f"Device {device['hostname']} is non-compliant: {violations}")
        failed += 1
    else:
        print(f"Device {device['hostname']} is compliant")
        passed += 1

print(f"\nSummary: Total devices: {total}, Passed: {passed}, Failed: {failed}, Errors: {errors}")

