#!/usr/bin/env python3
"""Validate detections/*.yaml, rules/*.yml, and fixture coverage."""

from __future__ import annotations

import json
import re
import sys
import uuid
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
VALID_SEVERITIES = {"critical", "high", "medium", "low"}
REQUIRED_DETECTION_FIELDS = {
    "id",
    "title",
    "platform",
    "log_source",
    "severity",
    "tactic",
    "signal",
    "false_positives",
    "triage_steps",
    "verification_query",
}
REQUIRED_RULE_FIELDS = {
    "title",
    "id",
    "status",
    "description",
    "logsource",
    "detection",
    "falsepositives",
    "level",
    "tags",
}
SUBTECHNIQUE_TAG_RE = re.compile(r"^attack\.t\d{4}", re.IGNORECASE)


def validate_all(root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []
    detections_dir = root / "detections"
    rules_dir = root / "rules"
    fixtures_dir = root / "fixtures"

    det_files = sorted(detections_dir.glob("*.yaml"))
    if not det_files:
        errors.append("No detection YAML files found in detections/")

    seen_det_ids: set[str] = set()
    linked_rule_files: set[Path] = set()

    for det_file in det_files:
        data = yaml.safe_load(det_file.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("detections"), list):
            errors.append(f"{det_file.name}: missing top-level 'detections' list")
            continue

        for entry in data["detections"]:
            if not isinstance(entry, dict):
                errors.append(f"{det_file.name}: detection entry is not a mapping")
                continue
            det_id = entry.get("id", "<missing>")
            missing = REQUIRED_DETECTION_FIELDS - set(entry.keys())
            if missing:
                errors.append(f"{det_file.name} ({det_id}): missing fields {sorted(missing)}")
            if det_id in seen_det_ids:
                errors.append(f"{det_file.name}: duplicate detection id {det_id}")
            seen_det_ids.add(det_id)

            sev = entry.get("severity")
            if sev not in VALID_SEVERITIES:
                errors.append(f"{det_file.name} ({det_id}): invalid severity '{sev}'")

            tactics = entry.get("tactic")
            if not isinstance(tactics, list) or not (1 <= len(tactics) <= 2):
                errors.append(f"{det_file.name} ({det_id}): tactic must be a list of 1 to 2 items")

            for list_field in ("false_positives", "triage_steps"):
                val = entry.get(list_field)
                if not isinstance(val, list) or len(val) == 0:
                    errors.append(f"{det_file.name} ({det_id}): {list_field} must be a non-empty list")

            rule_file = entry.get("rule_file")
            if rule_file is not None:
                resolved = (root / rule_file).resolve()
                if not resolved.is_file():
                    errors.append(f"{det_file.name} ({det_id}): rule_file does not exist: {rule_file}")
                else:
                    linked_rule_files.add(resolved)

    rule_files = sorted(rules_dir.glob("*.yml"))
    if not rule_files:
        errors.append("No Sigma rule files found in rules/")

    rule_ids: dict[str, str] = {}
    for rule_file in rule_files:
        data = yaml.safe_load(rule_file.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            errors.append(f"{rule_file.name}: rule YAML is not a mapping")
            continue
        missing = REQUIRED_RULE_FIELDS - set(data.keys())
        if missing:
            errors.append(f"{rule_file.name}: missing Sigma fields {sorted(missing)}")
            continue

        rule_id = str(data["id"])
        try:
            uuid.UUID(rule_id)
        except ValueError:
            errors.append(f"{rule_file.name}: id '{rule_id}' is not a valid UUID")

        if rule_id in rule_ids:
            errors.append(f"{rule_file.name}: duplicate rule id {rule_id} (also in {rule_ids[rule_id]})")
        rule_ids[rule_id] = rule_file.name

        if data.get("level") not in VALID_SEVERITIES:
            errors.append(f"{rule_file.name}: invalid level '{data.get('level')}'")

        tags = data.get("tags", [])
        if not isinstance(tags, list) or not (1 <= len(tags) <= 2):
            errors.append(f"{rule_file.name}: tags must contain 1 to 2 high-level attack.<tactic> items")
        else:
            for tag in tags:
                if not isinstance(tag, str) or not tag.startswith("attack.") or SUBTECHNIQUE_TAG_RE.match(tag):
                    errors.append(f"{rule_file.name}: invalid or overly granular tag '{tag}'")

        if rule_file.resolve() not in linked_rule_files:
            errors.append(f"{rule_file.name}: Sigma rule is not linked from any detections/*.yaml entry")

    # Verify every rule has at least one positive and one negative fixture
    positive_counts: dict[str, int] = {rid: 0 for rid in rule_ids}
    negative_counts: dict[str, int] = {rid: 0 for rid in rule_ids}

    for fixture_file in sorted(fixtures_dir.glob("*.jsonl")):
        for line_no, raw in enumerate(fixture_file.read_text(encoding="utf-8").splitlines(), start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                event: dict[str, Any] = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"{fixture_file.name}:{line_no}: invalid JSON ({exc})")
                continue
            meta = event.get("_meta", {})
            expected = meta.get("expected_rules", [])
            covers = meta.get("covers_rule")
            for rid in expected:
                if rid not in rule_ids:
                    errors.append(f"{fixture_file.name}:{line_no}: unknown expected_rule {rid}")
                else:
                    positive_counts[rid] += 1
            if not expected and covers:
                if covers not in rule_ids:
                    errors.append(f"{fixture_file.name}:{line_no}: unknown covers_rule {covers}")
                else:
                    negative_counts[covers] += 1

    for rid, fname in rule_ids.items():
        if positive_counts[rid] < 1:
            errors.append(f"{fname} ({rid}): missing positive fixture event")
        if negative_counts[rid] < 1:
            errors.append(f"{fname} ({rid}): missing negative fixture event")

    return errors


def main() -> int:
    errors = validate_all(REPO_ROOT)
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1
    print("OK: Catalog, Sigma rules, and fixture coverage validated successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
