#!/usr/bin/env python3
"""Aggregate the merged learn reports in evolution/reports/ into one digest (R17, the Learn step).

    learn_digest.py REPORTS_DIR [--corpus demo] [--new NAME.json] [--markdown]

Every run totals ALL reports in REPORTS_DIR, old and new. --new marks the report(s) the learn PR that started this run
added. --corpus scans SupplAIGuard's own demo corpus offline and says which catalog rules already have a regression
case there (a rule fixed in the wild with no case in the corpus is a fixture gap).

Each report was written by evolution_report.py and reached main through a reviewed learn PR. They still come from other
repositories, so every file is checked against the exact fields evolution_report.py writes; anything else is counted
as rejected and left out. Rule ids must look like scanner rule ids. Standard library only; no network.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

FIELDS = {"v", "date", "scanner_version", "complete", "outcome", "fixed", "remaining"}
ITEM_FIELDS = {"rule_id", "severity", "count"}
SEVERITIES = ("critical", "high", "medium", "low", "unknown")
OUTCOMES = {"fixed", "no_change", "unverified"}
RULE_ID = re.compile(r"^(?:[A-Z]{3}-\d{3}|[a-z_]{3,40})$")
CATALOG_ID = re.compile(r"^[A-Z]{3}-\d{3}$")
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


def corpus_rules(corpus_dir: Path) -> set[str]:
    """Catalog rule ids SupplAIGuard's own demo corpus produces when scanned offline (deterministic, no network).

    A rule in this set has a regression case: a change that broke the rule would show in the corpus. Dependency
    findings need OSV, so they are never counted here."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import sg_scan  # noqa: PLC0415 (only needed with --corpus)

    found: set[str] = set()
    for d in sorted(p for p in corpus_dir.iterdir() if p.is_dir()) if corpus_dir.is_dir() else []:
        out = sg_scan.run_scan(d, offline=True)
        found |= {f["rule_id"] for f in out["findings"]
                  if isinstance(f.get("rule_id"), str) and CATALOG_ID.match(f["rule_id"])}
    return found


def digest(reports_dir: Path, corpus: set[str] | None = None, new: set[str] | None = None) -> dict:
    """Totals over EVERY valid report in reports_dir. `new` names the files added by the learn PR behind this run."""
    rules: dict[str, dict] = {}
    outcomes = {o: 0 for o in sorted(OUTCOMES)}
    used, rejected, dates, versions, new_used = 0, [], [], set(), []
    for p in sorted(reports_dir.glob("*.json")) if reports_dir.is_dir() else []:
        try:
            report = json.loads(p.read_bytes().decode("utf-8")) if p.stat().st_size <= MAX_BYTES else None
        except (OSError, ValueError, UnicodeDecodeError):
            report = None
        if not valid(report):
            rejected.append(p.name)
            continue
        used += 1
        is_new = bool(new) and p.name in new
        if is_new:
            new_used.append(p.name)
        outcomes[report["outcome"]] += 1
        dates.append(report["date"])
        versions.add(report["scanner_version"])
        for key in ("fixed", "remaining"):
            seen = set()
            for i in report[key]:
                r = rules.setdefault(i["rule_id"], {"fixed": 0, "remaining": 0, "reports_fixed": 0,
                                                    "reports_remaining": 0, "severities": set(), "new_fixed": 0})
                r[key] += i["count"]
                r["severities"].add(i["severity"])
                if is_new and key == "fixed":
                    r["new_fixed"] += i["count"]
                seen.add(i["rule_id"])
            for rid in seen:
                rules[rid][f"reports_{key}"] += 1
    table = []
    for rid in sorted(rules):
        r = rules[rid]
        table.append({
            "rule_id": rid, "fixed": r["fixed"], "remaining": r["remaining"],
            "reports_fixed": r["reports_fixed"], "reports_remaining": r["reports_remaining"],
            "severities": [s for s in SEVERITIES if s in r["severities"]],
            "fixed_in_new_report": r["new_fixed"],
            # None when unknown: no corpus was given, or the id is not a catalog rule (vulnerable_dependency needs OSV)
            "regression_case_in_corpus": (rid in corpus) if corpus is not None and CATALOG_ID.match(rid) else None,
        })
    return {"reports": used, "new_reports": new_used, "rejected": rejected, "outcomes": outcomes,
            "first_date": min(dates) if dates else None, "last_date": max(dates) if dates else None,
            "scanner_versions": sorted(versions),
            "corpus_rules": sorted(corpus) if corpus is not None else None, "rules": table}


def markdown(d: dict) -> str:
    yn = {True: "yes", False: "**no**", None: "n/a"}
    head = f"Reports used: **{d['reports']}**"
    if d["reports"]:
        head += f" ({d['first_date']} to {d['last_date']})"
    if d["new_reports"]:
        head += f", new in this run: {', '.join(d['new_reports'])}"
    lines = [head, f"Rejected (wrong shape, left out): **{len(d['rejected'])}**", "",
             "| Rule | Fixed | Still open | Reports with a fix | Reports with it open | Fixed in the new report "
             "| Regression case in corpus | Severities |",
             "|---|---|---|---|---|---|---|---|"]
    for r in d["rules"]:
        lines.append(f"| `{r['rule_id']}` | {r['fixed']} | {r['remaining']} | {r['reports_fixed']} | "
                     f"{r['reports_remaining']} | {r['fixed_in_new_report']} | {yn[r['regression_case_in_corpus']]} | "
                     f"{', '.join(r['severities'])} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Digest of merged learn reports")
    ap.add_argument("reports_dir")
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--corpus", metavar="DIR", help="demo corpus: which catalog rules already have a regression case")
    ap.add_argument("--new", metavar="FILE", action="append", default=[], help="report file added by this run")
    try:
        a = ap.parse_args(argv[1:])
    except SystemExit:
        return 2
    corpus = corpus_rules(Path(a.corpus)) if a.corpus else None
    d = digest(Path(a.reports_dir), corpus, {Path(n).name for n in a.new})
    print(markdown(d) if a.markdown else json.dumps(d, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
