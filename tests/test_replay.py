from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import replay_check  # noqa: E402


def test_all_synthetic_fixtures():
    total, errors = replay_check.verify_fixtures(
        REPO_ROOT / "rules",
        REPO_ROOT / "fixtures",
    )
    assert total >= 32
    assert errors == [], f"Replay mismatches: {errors}"


def test_nested_list_and_modifiers():
    rule = {
        "id": "unit-test-1",
        "detection": {
            "selection_a": {
                "items.tags|contains|all": ["prod", "admin"],
            },
            "selection_b": {
                "actor.name|startswith": "svc-",
                "actor.domain|endswith": ".internal",
            },
            "filter_ok": {
                "actor.name": "svc-approved",
            },
            "condition": "all of selection_* and not filter_ok",
        },
    }
    hit_event = {
        "items": [{"tags": ["prod-us", "admin-role"]}],
        "actor": {"name": "svc-unknown", "domain": "corp.internal"},
    }
    filtered_event = {
        "items": [{"tags": ["prod-us", "admin-role"]}],
        "actor": {"name": "svc-approved", "domain": "corp.internal"},
    }
    miss_event = {
        "items": [{"tags": ["prod-us"]}],
        "actor": {"name": "svc-unknown", "domain": "corp.internal"},
    }
    assert replay_check.evaluate_rule(rule, hit_event) is True
    assert replay_check.evaluate_rule(rule, filtered_event) is False
    assert replay_check.evaluate_rule(rule, miss_event) is False


def test_boolean_vs_int_strictness():
    rule = {
        "id": "unit-test-bool",
        "detection": {
            "selection": {
                "flag": True,
                "code": 1,
            },
            "condition": "selection",
        },
    }
    assert replay_check.evaluate_rule(rule, {"flag": True, "code": 1}) is True
    assert replay_check.evaluate_rule(rule, {"flag": 1, "code": 1}) is False
    assert replay_check.evaluate_rule(rule, {"flag": True, "code": True}) is False
