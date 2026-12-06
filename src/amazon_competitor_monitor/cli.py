"""Command line for the competitor monitor."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from amazon_competitor_monitor.client import Client, PangolinfoError
from amazon_competitor_monitor.config import ConfigError, load_dotenv, load_watchlist
from amazon_competitor_monitor.constants import API_BASE
from amazon_competitor_monitor.demo import demo_changes
from amazon_competitor_monitor.diff import diff_snapshots
from amazon_competitor_monitor.notify import load_channels
from amazon_competitor_monitor.runner import RunAbort, run_watchlist
from amazon_competitor_monitor.store import SnapshotStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="amazon-competitor-monitor",
        description="Watch Amazon ASINs through Pangolinfo's structured API and diff the documented fields.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="Diff the labeled example fixtures. Does not call the API.")
    demo.add_argument("--out", type=Path, help="Write the example report to this path.")
    demo.set_defaults(func=cmd_demo)

    run = sub.add_parser("run", help="Fetch the watch list, store snapshots, diff, and notify.")
    run.add_argument("--config", default="config/watchlist.json", help="Watch list JSON.")
    run.add_argument("--database", default="data/monitor.sqlite3")
    run.add_argument("--allow-examples", action="store_true", help="Fetch targets marked example. May spend credits.")
    run.set_defaults(func=cmd_run)

    diff = sub.add_parser("diff", help="Diff two snapshot JSON files.")
    diff.add_argument("--before", required=True, type=Path)
    diff.add_argument("--after", required=True, type=Path)
    diff.set_defaults(func=cmd_diff)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ConfigError, PangolinfoError, RunAbort, FileNotFoundError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


def cmd_demo(args) -> int:
    _changes, report = demo_changes()
    sys.stdout.write(report)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
    return 0


def cmd_diff(args) -> int:
    before = json.loads(args.before.read_text(encoding="utf-8"))
    after = json.loads(args.after.read_text(encoding="utf-8"))
    changes = diff_snapshots(before, after)
    print(json.dumps(changes, indent=2, ensure_ascii=False))
    return 0


def cmd_run(args) -> int:
    load_dotenv()
    watchlist = load_watchlist(args.config)
    api_key = os.environ.get("PANGOLINFO_API_KEY", "").strip()
    live_targets = [target for target in watchlist.targets if args.allow_examples or not target.example]
    if live_targets and not api_key:
        print(
            "PANGOLINFO_API_KEY is not set. Skipping the run without calling the API.",
            file=sys.stderr,
        )
        return 0
    channels = load_channels()
    client = None
    if live_targets:
        client = Client(api_key, base_url=os.environ.get("PANGOLINFO_API_BASE", API_BASE))
    result = run_watchlist(
        watchlist,
        client=client,
        store=SnapshotStore(args.database),
        channels=channels,
        allow_examples=args.allow_examples,
    )
    if result.skipped:
        print(result.reason)
        return 0
    sys.stdout.write(result.report)
    if result.notifications_sent:
        print(
            "Notified via "
            + ", ".join(result.notifications_sent)
            + f" for {len(result.changes)} change(s)."
        )
    elif result.changes:
        print("No notification channel is configured. Changes were printed and stored, not sent.")
    if result.notification_errors:
        print("Notification failed: " + "; ".join(result.notification_errors), file=sys.stderr)
        print(
            "The snapshot is already stored, so this change will not be detected again on the next run.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
