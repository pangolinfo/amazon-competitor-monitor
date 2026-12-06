"""Build a report from the labeled example fixtures. No network."""

from __future__ import annotations

import json
from pathlib import Path

from amazon_competitor_monitor.diff import diff_snapshots
from amazon_competitor_monitor.report import render_report

DEFAULT_FIXTURES = Path(__file__).resolve().parents[2] / "examples" / "fixtures" / "cases"


def load_cases(fixtures_dir: Path | None = None) -> list[tuple[dict, dict]]:
    root = fixtures_dir or DEFAULT_FIXTURES
    pairs = []
    if not root.exists():
        raise FileNotFoundError(f"Example fixtures not found: {root}")
    for case_dir in sorted(path for path in root.iterdir() if path.is_dir()):
        before = json.loads((case_dir / "before.json").read_text(encoding="utf-8"))
        after = json.loads((case_dir / "after.json").read_text(encoding="utf-8"))
        pairs.append((before, after))
    if not pairs:
        raise FileNotFoundError(f"No example cases in {root}")
    return pairs


def demo_changes(fixtures_dir: Path | None = None) -> tuple[list[dict], str]:
    changes: list[dict] = []
    for before, after in load_cases(fixtures_dir):
        if not before.get("example") or not after.get("example"):
            raise ValueError("Example fixtures must set example to true.")
        changes.extend(diff_snapshots(before, after))
    report = render_report(changes, example=True)
    return changes, report
