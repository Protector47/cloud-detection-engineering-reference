#!/usr/bin/env python3
"""Standalone Sigma-subset replay engine for cloud control-plane JSONL logs."""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def resolve_field(event: Any, dotted_path: str) -> list[Any]:
    """Resolve a dotted field path across nested dicts and lists."""
    parts = dotted_path.split(".")
    current: list[Any] = [event]
    for part in parts:
        next_values: list[Any] = []
        for item in current:
            if isinstance(item, dict) and part in item:
                val = item[part]
                if isinstance(val, list):
                    next_values.extend(val)
                else:
                    next_values.append(val)
            elif isinstance(item, list):
                for elem in item:
                    if isinstance(elem, dict) and part in elem:
                        val = elem[part]
                        if isinstance(val, list):
                            next_values.extend(val)
                        else:
                            next_values.append(val)
        current = next_values
        if not current:
            break
    return current


def _match_single(value: Any, pattern: Any, mode: str) -> bool:
    if pattern is None:
        return value is None
    if value is None:
        return False
    if isinstance(pattern, bool) or isinstance(value, bool):
        if isinstance(pattern, bool) and isinstance(value, bool):
            return value is pattern
        return False
    if mode == "exact" and isinstance(pattern, (int, float)) and isinstance(value, (int, float)):
        return value == pattern

    val_s = str(value).lower()
    pat_s = str(pattern).lower()
    if mode == "exact":
        return val_s == pat_s
    if mode == "contains":
        return pat_s in val_s
    if mode == "startswith":
        return val_s.startswith(pat_s)
    if mode == "endswith":
        return val_s.endswith(pat_s)
    raise ValueError(f"Unsupported modifier mode: {mode}")


def _match_field(event: dict[str, Any], field_expr: str, expected: Any) -> bool:
    parts = field_expr.split("|")
    field_path = parts[0]
    modifiers = [m.lower() for m in parts[1:]]

    require_all = "all" in modifiers
    mode = "exact"
    for mod in modifiers:
        if mod in ("contains", "startswith", "endswith"):
            mode = mod
        elif mod == "all":
            continue
        else:
            raise ValueError(f"Unsupported Sigma modifier: {mod}")

    values = resolve_field(event, field_path)
    if not values:
        return expected is None

    patterns = expected if isinstance(expected, list) else [expected]
    if require_all:
        return all(any(_match_single(v, p, mode) for v in values) for p in patterns)
    return any(_match_single(v, p, mode) for p in patterns for v in values)


def _match_block(event: dict[str, Any], block: Any) -> bool:
    if isinstance(block, dict):
        return all(_match_field(event, k, v) for k, v in block.items())
    if isinstance(block, list):
        return any(_match_block(event, sub) for sub in block)
    raise ValueError(f"Unsupported selection block type: {type(block).__name__}")


_TOKEN_RE = re.compile(
    r"\s*(?:(\()|(\))|\b(and|or|not)\b|\b(1|all)\s+of\s+([A-Za-z0-9_*?-]+)|([A-Za-z0-9_.-]+))"
)


def _tokenize_condition(condition: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(condition):
        if condition[pos].isspace():
            pos += 1
            continue
        match = _TOKEN_RE.match(condition, pos)
        if not match:
            raise ValueError(f"Unexpected token in condition at offset {pos}: {condition[pos:]}")
        if match.group(1):
            tokens.append(("LPAREN", "("))
        elif match.group(2):
            tokens.append(("RPAREN", ")"))
        elif match.group(3):
            tokens.append((match.group(3).upper(), match.group(3).lower()))
        elif match.group(4):
            tokens.append(("QUANT", f"{match.group(4)}|{match.group(5)}"))
        elif match.group(6):
            tokens.append(("IDENT", match.group(6)))
        pos = match.end()
    return tokens


class _ConditionParser:
    def __init__(self, tokens: list[tuple[str, str]], results: dict[str, bool]) -> None:
        self.tokens = tokens
        self.results = results
        self.pos = 0

    def _peek(self) -> tuple[str, str] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _consume(self, expected_type: str | None = None) -> tuple[str, str]:
        tok = self._peek()
        if tok is None:
            raise ValueError("Unexpected end of condition")
        if expected_type and tok[0] != expected_type:
            raise ValueError(f"Expected {expected_type}, got {tok}")
        self.pos += 1
        return tok

    def parse(self) -> bool:
        val = self._parse_or()
        if self._peek() is not None:
            raise ValueError(f"Trailing token in condition: {self._peek()}")
        return val

    def _parse_or(self) -> bool:
        left = self._parse_and()
        while self._peek() and self._peek()[0] == "OR":
            self._consume("OR")
            right = self._parse_and()
            left = left or right
        return left

    def _parse_and(self) -> bool:
        left = self._parse_not()
        while self._peek() and self._peek()[0] == "AND":
            self._consume("AND")
            right = self._parse_not()
            left = left and right
        return left

    def _parse_not(self) -> bool:
        if self._peek() and self._peek()[0] == "NOT":
            self._consume("NOT")
            return not self._parse_not()
        return self._parse_primary()

    def _parse_primary(self) -> bool:
        tok = self._peek()
        if tok is None:
            raise ValueError("Unexpected end of condition")
        if tok[0] == "LPAREN":
            self._consume("LPAREN")
            val = self._parse_or()
            self._consume("RPAREN")
            return val
        if tok[0] == "QUANT":
            _, spec = self._consume("QUANT")
            quant, pattern = spec.split("|", 1)
            if pattern == "them":
                matched_keys = list(self.results.keys())
            else:
                matched_keys = [k for k in self.results if fnmatch.fnmatch(k, pattern)]
            if not matched_keys:
                raise ValueError(f"Condition pattern matched no selection blocks: {pattern}")
            if quant == "1":
                return any(self.results[k] for k in matched_keys)
            return all(self.results[k] for k in matched_keys)
        if tok[0] == "IDENT":
            _, ident = self._consume("IDENT")
            if ident not in self.results:
                raise ValueError(f"Unknown selection block in condition: {ident}")
            return self.results[ident]
        raise ValueError(f"Unexpected token in condition: {tok}")


def evaluate_rule(rule: dict[str, Any], event: dict[str, Any]) -> bool:
    """Evaluate a loaded Sigma rule dictionary against a single event dictionary."""
    detection = rule.get("detection", {})
    condition = detection.get("condition")
    if not isinstance(condition, str) or not condition.strip():
        raise ValueError(f"Rule {rule.get('id')} is missing a valid condition")

    block_results: dict[str, bool] = {}
    for key, block in detection.items():
        if key == "condition":
            continue
        block_results[key] = _match_block(event, block)

    tokens = _tokenize_condition(condition)
    return _ConditionParser(tokens, block_results).parse()


def load_rules(rules_path: Path) -> list[dict[str, Any]]:
    """Load Sigma YAML rules from a file or directory."""
    files = [rules_path] if rules_path.is_file() else sorted(rules_path.glob("*.yml"))
    rules: list[dict[str, Any]] = []
    for path in files:
        with path.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
        if not isinstance(data, dict):
            raise ValueError(f"Invalid Sigma rule YAML: {path}")
        data["_source_file"] = str(path)
        rules.append(data)
    return rules


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON in {path}:{line_no}: {exc}") from exc
            if not isinstance(obj, dict):
                raise ValueError(f"Expected JSON object in {path}:{line_no}")
            events.append(obj)
    return events


def verify_fixtures(rules_dir: Path, fixtures_dir: Path) -> tuple[int, list[str]]:
    """Verify all JSONL fixtures against Sigma rules. Returns (event_count, errors)."""
    rules = load_rules(rules_dir)
    fixture_files = sorted(fixtures_dir.glob("*.jsonl"))
    errors: list[str] = []
    total_events = 0

    for fixture_file in fixture_files:
        events = load_jsonl(fixture_file)
        for idx, event in enumerate(events, start=1):
            total_events += 1
            meta = event.get("_meta")
            if not isinstance(meta, dict) or "expected_rules" not in meta:
                errors.append(f"{fixture_file.name}:{idx}: missing _meta.expected_rules")
                continue
            expected = sorted(meta["expected_rules"])
            matched = sorted(rule["id"] for rule in rules if evaluate_rule(rule, event))
            if matched != expected:
                scenario = meta.get("scenario", f"line-{idx}")
                errors.append(
                    f"{fixture_file.name}:{idx} ({scenario}): expected {expected}, got {matched}"
                )
    return total_events, errors


def scan_stream(rules_path: Path, input_path: Path, as_json: bool = False) -> int:
    rules = load_rules(rules_path)
    events = load_jsonl(input_path)
    hits = 0
    for idx, event in enumerate(events, start=1):
        for rule in rules:
            if evaluate_rule(rule, event):
                hits += 1
                record = {
                    "line": idx,
                    "rule_id": rule["id"],
                    "title": rule["title"],
                    "level": rule.get("level", "unknown"),
                }
                if as_json:
                    print(json.dumps(record))
                else:
                    print(f"[MATCH] line={idx} level={record['level']} id={record['rule_id']} title={record['title']}")
    if not as_json:
        print(f"Scanned {len(events)} events with {len(rules)} rules: {hits} alert(s).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate Sigma rules against cloud JSONL audit logs.")
    parser.add_argument("--verify-fixtures", action="store_true", help="Verify all fixtures/*.jsonl against rules/*.yml")
    parser.add_argument("--rules", type=Path, default=REPO_ROOT / "rules", help="Path to Sigma rules directory or file")
    parser.add_argument("--fixtures", type=Path, default=REPO_ROOT / "fixtures", help="Path to fixtures directory")
    parser.add_argument("--input", type=Path, help="Path to a JSONL log file to scan")
    parser.add_argument("--json", action="store_true", help="Emit JSON lines when scanning with --input")
    args = parser.parse_args()

    if args.verify_fixtures:
        total, errors = verify_fixtures(args.rules, args.fixtures)
        if errors:
            for err in errors:
                print(f"FAIL: {err}", file=sys.stderr)
            print(f"Fixture verification failed: {len(errors)} mismatch(es) across {total} events.", file=sys.stderr)
            return 1
        print(f"OK: Verified {total} synthetic events across {args.fixtures} with 0 mismatches.")
        return 0

    if args.input:
        return scan_stream(args.rules, args.input, as_json=args.json)

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
