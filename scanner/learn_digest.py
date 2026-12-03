#!/usr/bin/env python3
"""Aggregate the merged learn reports in evolution/reports/ into one digest (R17, the Learn step).

    learn_digest.py REPORTS_DIR            -> digest JSON on stdout
    learn_digest.py REPORTS_DIR --markdown -> the same digest as a Markdown table

Each report was written by evolution_report.py and reached main through a reviewed learn PR. They still come from other
repositories, so every file is checked against the exact fields evolution_report.py writes; anything else is counted
as rejected and left out. Rule ids must look like scanner rule ids. Standard library only; no network.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

FIELDS = {"v", "date", "scanner_version", "complete", "outcome", "fixed", "remaining"}
ITEM_FIELDS = {"rule_id", "severity", "count"}
SEVERITIES = ("critical", "high", "medium", "low", "unknown")
OUTCOMES = {"fixed", "no_change", "unverified"}
RULE_ID = re.compile(r"^(?:[A-Z]{3}-\d{3}|[a-z_]{3,40})$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_BYTES = 64 * 1024


def _items_ok(items) -> bool:
    return isinstance(items, list) and len(items) <= 200 and all(
        isinstance(i, dict) and set(i) == ITEM_FIELDS and isinstance(i["rule_id"], str) and RULE_ID.match(i["rule_id"])
        and i["severity"] in SEVERITIES and isinstance(i["count"], int) and not isinstance(i["count"], bool)
        and 0 < i["count"] <= 10_000 for i in items)


def valid(report) -> bool:
    return (isinstance(report, dict) and set(report) == FIELDS and report["v"] == 1
            and isinstance(report["date"], str) and DATE.match(report["date"])
            and isinstance(report["scanner_version"], str) and len(report["scanner_version"]) <= 20
            and isinstance(report["complete"], bool) and report["outcome"] in OUTCOMES
            and _items_ok(report["fixed"]) and _items_ok(report["remaining"]))


def digest(reports_dir: Path) -> dict:
    rules: dict[str, dict] = {}
    outcomes = {o: 0 for o in sorted(OUTCOMES)}
    used, rejected, dates, versions = 0, [], [], set()
    for p in sorted(reports_dir.glob("*.json")) if reports_dir.is_dir() else []:
        try:
            report = json.loads(p.read_bytes()[:MAX_BYTES + 1].decode("utf-8")) if p.stat().st_size <= MAX_BYTES else None
        except (OSError, ValueError, UnicodeDecodeError):
            report = None
        if not valid(report):
            rejected.append(p.name)
            continue
        used += 1
        outcomes[report["outcome"]] += 1
        dates.append(report["date"])
        versions.add(report["scanner_version"])
        for key in ("fixed", "remaining"):
            seen = set()
            for i in report[key]:
                r = rules.setdefault(i["rule_id"], {"fixed": 0, "remaining": 0, "reports_fixed": 0, "reports_remaining": 0,
                                                    "severities": set()})
                r[key] += i["count"]
                r["severities"].add(i["severity"])
                seen.add(i["rule_id"])
            for rid in seen:
                rules[rid][f"reports_{key}"] += 1
    table = []
    for rid in sorted(rules):
        r = rules[rid]
        table.append({"rule_id": rid, "fixed": r["fixed"], "remaining": r["remaining"],
                      "reports_fixed": r["reports_fixed"], "reports_remaining": r["reports_remaining"],
                      "severities": [s for s in SEVERITIES if s in r["severities"]]})
    return {"reports": used, "rejected": rejected, "outcomes": outcomes,
            "first_date": min(dates) if dates else None, "last_date": max(dates) if dates else None,
            "scanner_versions": sorted(versions), "rules": table}


def markdown(d: dict) -> str:
    lines = [f"Reports used: **{d['reports']}**" + (f" ({d['first_date']} to {d['last_date']})" if d["reports"] else ""),
             f"Rejected (wrong shape, left out): **{len(d['rejected'])}**", "",
             "| Rule | Fixed | Still open | Reports with a fix | Reports with it open | Severities |", "|---|---|---|---|---|---|"]
    lines += [f"| `{r['rule_id']}` | {r['fixed']} | {r['remaining']} | {r['reports_fixed']} | {r['reports_remaining']} | "
              f"{', '.join(r['severities'])} |" for r in d["rules"]]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3) or (len(argv) == 3 and argv[2] != "--markdown"):
        print(__doc__, file=sys.stderr)
        return 2
    d = digest(Path(argv[1]))
    print(markdown(d) if len(argv) == 3 else json.dumps(d, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
