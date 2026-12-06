"""Plain-text reports. Example runs are labeled as fixtures."""

from __future__ import annotations

from collections import OrderedDict


def render_report(changes: list[dict], *, example: bool, notices: list[dict] | None = None) -> str:
    notices = notices or []
    lines = []
    if example:
        lines.append("EXAMPLE REPORT. Fixture data, not a live Amazon result.")
    else:
        lines.append("Competitor monitor report.")
    lines.append(f"{len(changes)} change(s). {len(notices)} notice(s).")
    lines.append("")
    if not changes:
        lines.append("No field changes against the previous snapshot.")
    grouped: OrderedDict[tuple, list[dict]] = OrderedDict()
    for change in changes:
        key = (change.get("target_id"), change.get("asin"), change.get("site"), change.get("label"))
        grouped.setdefault(key, []).append(change)
    for (_target_id, asin, site, label), items in grouped.items():
        lines.append(f"{label} · {asin} · {site}")
        for item in items:
            lines.append(f"- {item['summary']}")
            if item.get("next"):
                lines.append(f"  Next: {item['next']}")
        lines.append("")
    if notices:
        lines.append("Notices")
        for notice in notices:
            lines.append(
                f"- {notice.get('target_id')} {notice.get('source')}: "
                f"{notice.get('code')} {notice.get('message')}"
            )
        lines.append("")
    lines.append("Fields are the documented Pangolinfo response fields. Price numbers are parsed from those strings.")
    return "\n".join(lines).rstrip() + "\n"
