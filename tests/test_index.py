from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_index  # noqa: E402


def test_detection_index_up_to_date():
    index_path = REPO_ROOT / "docs" / "detection-index.md"
    assert index_path.is_file(), "docs/detection-index.md is missing"
    expected = build_index.render_index(REPO_ROOT)
    assert index_path.read_text(encoding="utf-8") == expected
