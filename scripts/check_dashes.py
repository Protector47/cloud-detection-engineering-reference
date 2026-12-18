#!/usr/bin/env python3
"""Fail if any repository text file contains U+2014 (em dash) or U+2013 (en dash)."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache", ".mypy_cache"}
FORBIDDEN = {
    "\u2014": "U+2014 (em dash)",
    "\u2013": "U+2013 (en dash)",
}


def scan_repo(root: Path = REPO_ROOT) -> list[str]:
    violations: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for line_no, line in enumerate(text.splitlines(), start=1):
            for ch, label in FORBIDDEN.items():
                if ch in line:
                    rel = path.relative_to(root)
                    violations.append(f"{rel}:{line_no}: contains forbidden {label}")
    return violations


def main() -> int:
    violations = scan_repo(REPO_ROOT)
    if violations:
        for item in violations:
            print(f"FAIL: {item}", file=sys.stderr)
        print(f"Found {len(violations)} dash policy violation(s).", file=sys.stderr)
        return 1
    print("OK: Zero em dashes (U+2014) or en dashes (U+2013) found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
