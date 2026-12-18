from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_dashes  # noqa: E402


def test_no_em_or_en_dashes():
    violations = check_dashes.scan_repo(REPO_ROOT)
    assert violations == [], f"Dash policy violations: {violations}"
