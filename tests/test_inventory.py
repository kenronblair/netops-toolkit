from scripts.inventory import check_compliance, validate_device, load_inventory
import pytest
import json
import yaml

def test_compliant_device():
    device = {
        "hostname": "ASW-01",
        "management_vlan": 99,
        "ssh": True,
        "telnet": False
    }

    result = check_compliance(device)

    assert result == []

def test_incorrect_management_vlan():
    device = {
        "hostname": "ASW-02",
        "management_vlan": 10,
        "ssh": True,
        "telnet": False
    }

    result = check_compliance(device)

    assert result == ["Incorrect VLAN"]

def test_ssh_disabled():
    device = {
        "hostname": "ASW-03",
        "management_vlan": 99,
        "ssh": False,
        "telnet": False
    }

    result = check_compliance(device)

    assert result == ["SSH disabled"]

def test_telnet_enabled():
    device = {
        "hostname": "ASW-04",
        "management_vlan": 99,
        "ssh": True,
        "telnet": True
    }

    result = check_compliance(device)

    assert result == ["Telnet enabled"]

def test_multiple_violations():
    device = {
        "hostname": "ASW-05",
        "management_vlan": 10,
        "ssh": False,
        "telnet": True
    }

    result = check_compliance(device)

    assert result == ["Incorrect VLAN", "SSH disabled", "Telnet enabled"]

def test_valid_device():
    device = {
        "hostname": "ASW-06",
        "management_vlan": 10,
        "ssh": False,
        "telnet": True
    }

    result = validate_device(device)

    assert result == []

def test_missing_ssh():
    device = {
        "hostname": "ASW-07",
        "management_vlan": 99,
        "telnet": False
    }

    result = validate_device(device)

    assert result == ["ssh"]

def test_missing_multiple_fields():
    device = {
        "hostname": "ASW-08"
    }

    result = validate_device(device)

    assert result == ["management_vlan", "ssh", "telnet"]

@pytest.mark.parametrize(
    "field, value, expected",
    [
        ("management_vlan", "99", ["management_vlan must be an integer"]),
        ("ssh", "False", ["ssh must be a boolean"]),
        ("telnet", 0, ["telnet must be a boolean"]),
        ("management_vlan", True, ["management_vlan must be an integer"]),
        ("ssh", 1, ["ssh must be a boolean"]),
        ("telnet", None, ["telnet must be a boolean"])
    ]
)
def test_invalid_field_types(field, value, expected):
    device = {
        "hostname": "ASW-09",
        "management_vlan": 99,
        "ssh": True,
        "telnet": False
    }
    device[field] = value

    result = validate_device(device)

    assert result == expected


@pytest.mark.parametrize(
    "vlan, expected",
    [
        (0, ["management_vlan must be between 1 and 4094"]),
        (1, []),
        (4094, []),
        (4095, ["management_vlan must be between 1 and 4094"])
    ]
)
def test_vlan_boundaries(vlan, expected):
    device = {
        "hostname": "ASW-12",
        "management_vlan": vlan,
        "ssh": True,
        "telnet": False
    }

    result = validate_device(device)

    assert result == expected

@pytest.mark.parametrize(
    "hostname, expected",
    [
        ("ASW-01", []),
        ("", ["hostname cannot be empty"]),
        (None, ["hostname must be a string"]),
        (123, ["hostname must be a string"]),
        (True, ["hostname must be a string"]),
        ("   ", ["hostname cannot be empty"]),
        ("\t", ["hostname cannot be empty"]),
        ("\n", ["hostname cannot be empty"])

    ]
)
def test_hostname_validation(hostname, expected):
    device = {
        "hostname": hostname,
        "management_vlan": 99,
        "ssh": True,
        "telnet": False
    }

    result = validate_device(device)

    assert result == expected

def test_unsupported_file_extension():
    with pytest.raises(ValueError):
        load_inventory("inventory/devices.txt")

def test_missing_inventory_file():
    with pytest.raises(FileNotFoundError):
        load_inventory("inventory/nonexistent.json")

def test_invalid_json(tmp_path):
    file = tmp_path / "invalid.json"

    file.write_text('[{ "hostname": "ASW-01",}]')

    with pytest.raises(json.JSONDecodeError):
        load_inventory(file)

def test_invalid_yaml(tmp_path):
    file = tmp_path / "invalid.yaml"

    file.write_text("hostname: [ASW-01")

    with pytest.raises(yaml.YAMLError):
        load_inventory(file)

def test_valid_json(tmp_path):
    file = tmp_path / "valid.json"

    file.write_text('[{ "hostname": "ASW-01", "management_vlan": 99, "ssh": true, "telnet": false }]')

    result = load_inventory(file)

    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0]["hostname"] == "ASW-01"
    assert result[0]["management_vlan"] == 99
    assert result[0]["ssh"] is True
    assert result[0]["telnet"] is False


@pytest.mark.parametrize(
    "extension",
    [
        ".yaml",
        ".yml"
    ]
)
def test_valid_yaml(tmp_path, extension):
    file = tmp_path / f"valid{extension}"

    file.write_text("- hostname: ASW-02\n"
                    "  management_vlan: 99\n"
                    "  ssh: true\n"
                    "  telnet: false")

    result = load_inventory(file)

    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0]["hostname"] == "ASW-02"
    assert result[0]["management_vlan"] == 99
    assert result[0]["ssh"] is True
    assert result[0]["telnet"] is False

def test_inventory_not_list(tmp_path):
    file = tmp_path / "invalid_structure.json"
    file.write_text('{ "hostname": "ASW-01",\n'
                    '  "management_vlan": 99,\n'
                    '  "ssh": true,\n'
                    '  "telnet": false }')

    with pytest.raises(ValueError):
        load_inventory(file)

@pytest.mark.parametrize(
    "device, expected",
    [
        ("ASW-02", ["Device must be a dictionary"]),
        (None, ["Device must be a dictionary"]),
        (42, ["Device must be a dictionary"]),
        ([], ["Device must be a dictionary"]),
        (False, ["Device must be a dictionary"])
    ]
)
def test_invalid_device_structure(device, expected):
    result = validate_device(device)
    assert result == expected