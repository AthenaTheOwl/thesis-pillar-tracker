from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from thesis_pillar_tracker.model import ArtifactError
from thesis_pillar_tracker.validation import validate_repo


def main() -> int:
    try:
        validate_repo(ROOT)
    except ArtifactError as exc:
        print(f"ERROR: {exc}")
        return 1
    print("OK: pillar schema validated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
