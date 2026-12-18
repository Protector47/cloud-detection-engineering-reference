from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import validate_catalog  # noqa: E402


def test_catalog_and_rules_valid():
    errors = validate_catalog.validate_all(REPO_ROOT)
    assert errors == [], f"Catalog validation errors: {errors}"


def test_expected_minimum_counts():
    det_files = list((REPO_ROOT / "detections").glob("*.yaml"))
    rule_files = list((REPO_ROOT / "rules").glob("*.yml"))
    fixture_files = list((REPO_ROOT / "fixtures").glob("*.jsonl"))
    assert len(det_files) == 4
    assert len(rule_files) == 16
    assert len(fixture_files) == 4
