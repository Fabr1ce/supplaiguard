"""kiro_credits.py: credits from stream-json metering events, never zero when unknown."""
import json
import subprocess
import sys
from pathlib import Path

import kiro_credits as kc

SCRIPT = Path(__file__).resolve().parents[1] / "kiro_credits.py"


def ev(t, **data):
    return json.dumps({"type": t, "data": data})


def chunk(text):
    return ev("sessionUpdate", update={"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": text}})


def test_sums_metering_and_takes_final_text():
    lines = [ev("metadata", meteringUsage=[{"value": 0.5, "unit": "credit"}]),
             ev("metadata", meteringUsage=[{"value": 1.25, "unit": "credit"}]),
             ev("runFinished", finalText="done")]
    assert kc.parse(lines) == ("done", 1.75)


def test_no_metering_is_unknown_not_zero():
    text, credits = kc.parse([chunk("a"), chunk("b")])
    assert (text, credits) == ("ab", None) and kc.fmt(credits) == "unknown"


def test_ignores_garbage_and_bad_values():
    lines = ["not json", "[]", ev("metadata", meteringUsage=[{"value": "9", "unit": "credit"}, {"value": -1}, {"value": True},
             {"value": float("inf")}, {"value": 2, "unit": "dollar"}, "x"]), ev("metadata", meteringUsage=[{"value": 0.1}])]
    assert kc.parse(lines)[1] == 0.1


def test_cli_writes_files_and_survives_missing_log(tmp_path):
    log = tmp_path / "r.jsonl"
    log.write_text(ev("metadata", meteringUsage=[{"value": 0.03025, "unit": "credit"}]) + "\n" + ev("runFinished", finalText="ok") + "\n")
    r = subprocess.run([sys.executable, str(SCRIPT), str(log), str(tmp_path / "t"), str(tmp_path / "c")], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "Kiro credits used: 0.03"
    assert (tmp_path / "t").read_text() == "ok" and (tmp_path / "c").read_text() == "0.03\n"
    r = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "missing"), str(tmp_path / "t2"), str(tmp_path / "c2")], capture_output=True, text=True)
    assert r.returncode == 0 and (tmp_path / "c2").read_text() == "unknown\n"
