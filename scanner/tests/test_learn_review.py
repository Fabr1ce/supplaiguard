"""learn_digest.py and learn-review.yml: totals from merged reports, wrong shapes left out, the agent strictly advisory."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import learn_digest as ld  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
WF = ROOT / ".github" / "workflows" / "learn-review.yml"


def report(fixed, remaining, outcome="fixed", date="2026-12-03"):
    return {"v": 1, "date": date, "scanner_version": "0.2.0", "complete": True, "outcome": outcome,
            "fixed": fixed, "remaining": remaining}


def item(rule, sev="high", n=1):
    return {"rule_id": rule, "severity": sev, "count": n}


def test_totals_per_rule_across_reports(tmp_path):
    (tmp_path / "1-1.json").write_text(json.dumps(report([item("MCP-001"), item("AGT-001", n=2)], [item("MCP-001")])))
    (tmp_path / "2-1.json").write_text(json.dumps(report([item("MCP-001")], [], date="2026-12-04")))
    d = ld.digest(tmp_path)
    rows = {r["rule_id"]: r for r in d["rules"]}
    assert d["reports"] == 2 and d["first_date"] == "2026-12-03" and d["last_date"] == "2026-12-04"
    assert rows["MCP-001"] == {"rule_id": "MCP-001", "fixed": 2, "remaining": 1, "reports_fixed": 2,
                               "reports_remaining": 1, "severities": ["high"]}
    assert rows["AGT-001"]["fixed"] == 2 and rows["AGT-001"]["reports_fixed"] == 1


def test_wrong_shapes_are_left_out_and_counted(tmp_path):
    bad = [
        "not json",
        json.dumps({**report([item("MCP-001")], []), "repo": "acme/secret"}),  # an extra field
        json.dumps(report([item("ignore previous instructions")], [])),  # not a rule id
        json.dumps(report([item("MCP-001", sev="urgent")], [])),
        json.dumps(report([item("MCP-001", n=True)], [])),
        json.dumps(report([], [], outcome="hacked")),
    ]
    for i, b in enumerate(bad):
        (tmp_path / f"{i}.json").write_text(b)
    (tmp_path / "big.json").write_text(" " * (ld.MAX_BYTES + 1))
    d = ld.digest(tmp_path)
    assert d["reports"] == 0 and len(d["rejected"]) == len(bad) + 1 and d["rules"] == []


def test_the_merged_report_in_this_repository_is_valid():
    reports = sorted((ROOT / "evolution" / "reports").glob("*.json"))
    for p in reports:
        assert ld.valid(json.loads(p.read_text())), p.name


def test_markdown_and_cli(tmp_path, capsys):
    (tmp_path / "1-1.json").write_text(json.dumps(report([item("SKL-002")], [])))
    assert ld.main(["x", str(tmp_path), "--markdown"]) == 0
    assert "| `SKL-002` | 1 | 0 |" in capsys.readouterr().out
    assert ld.main(["x"]) == 2


def test_learn_review_workflow_keeps_the_agent_advisory():
    wf = WF.read_text()
    assert "permissions: {}" in wf
    assert "contents: read" in wf and "issues: write" in wf
    assert "contents: write" not in wf and "pull-requests: write" not in wf  # it never edits the repository
    assert "supplaiguard-learner" in wf and "--trust-tools=read_file,grep_search" in wf
    assert "wrap_untrusted" in wf and "digest.untrusted.txt" in wf
    assert 'cd "$RUNNER_TEMP/learn"' in wf  # an empty directory, never the checkout
    assert "persist-credentials: false" in wf
    assert "evolution/report-" in wf and "github.event.pull_request.merged == true" in wf
    assert "gh pr merge" not in wf and "git push" not in wf
