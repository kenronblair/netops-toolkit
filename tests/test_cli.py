import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MIXED = ROOT / "tests/fixtures/mixed_devices.json"


def run_cli(folder, *args):
    return subprocess.run(
        [sys.executable, ROOT / "scripts/inventory.py", *args],
        cwd=folder, capture_output=True, text=True, timeout=10,
    )


def test_mixed_inventory(tmp_path):
    result = run_cli(tmp_path, MIXED)
    assert result.returncode == 0
    assert result.stdout.strip() == "Summary: Total devices: 9, Passed: 2, Failed: 1, Errors: 6"
    assert result.stderr.count("ERROR | Device Unknown") == 6
    assert "WARNING | Device ASW-03" in result.stderr
    assert "ASW-04" not in result.stderr
    log = (tmp_path / "inventory.log").read_text()
    assert "Device ASW-04 is compliant" in log
    assert result.stdout.strip() in log
    assert not (tmp_path / "reports").exists()


def test_reports(tmp_path):
    result = run_cli(tmp_path, MIXED, "--reports", "--strict")
    assert result.returncode == 2
    path = next((tmp_path / "reports").glob("*.json"))
    report = json.loads(path.read_text())
    assert report["summary"] == dict(total=9, passed=2, failed=1, errors=6)
    assert report["policy"]["management_vlan"] == 99
    assert report["devices"][7]["management_vlan"] == 10
    with path.with_suffix(".csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 9
    assert rows[7]["status"] == "failed"
    assert rows[8]["hostname"] == "ASW-04"


@pytest.mark.parametrize("case", ["missing.json", "unsupported.txt", "bad.json", "bad.yaml", "object.json"])
def test_bad_input(tmp_path, case):
    files = {"bad.json": "[", "bad.yaml": "[", "object.json": "{}"}
    if case in files:
        (tmp_path / case).write_text(files[case])
    result = run_cli(tmp_path, case)
    assert result.returncode == 1
    assert case in result.stderr
    assert "Traceback" not in result.stderr


def test_no_arguments(tmp_path):
    assert run_cli(tmp_path).returncode == 1


def test_custom_policy(tmp_path):
    device = dict(hostname="SW1", management_vlan=10, ssh=True, telnet=False)
    (tmp_path / "one.json").write_text(json.dumps([device]))
    policy = tmp_path / "custom.yaml"
    policy.write_text("management_vlan: 10\nssh: true\ntelnet: false\n")
    args = ("one.json", "--strict", "--policy", policy)
    assert run_cli(tmp_path, *args).returncode == 0
    policy.write_text("management_vlan: 10\nssh: false\ntelnet: true\n")
    result = run_cli(tmp_path, *args)
    assert result.returncode == 2
    assert "SSH enabled" in result.stderr and "Telnet disabled" in result.stderr
    policy.write_text("management_vlan: true\nssh: true\ntelnet: false\n")
    assert run_cli(tmp_path, *args).returncode == 1


def test_invalid_record_alone(tmp_path):
    (tmp_path / "one.json").write_text("[null]")
    assert run_cli(tmp_path, "one.json", "--strict").returncode == 2
