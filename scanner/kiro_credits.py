#!/usr/bin/env python3
"""Split a `kiro-cli chat --output-format stream-json` log into the agent's text and the Kiro credits it used.

    kiro_credits.py RUN.jsonl TEXT_OUT CREDITS_OUT

Credits come from the `metadata` events (`data.meteringUsage[]`, unit "credit"), summed over the run. If the log has
no metering event, or cannot be read, the credits file says `unknown`: a missing number is never reported as zero.
The text is the `finalText` of the last `runFinished` event, or the joined `agent_message_chunk` text if there is none.
The log is untrusted: only numbers are copied into CREDITS_OUT, and a bad line is skipped. Exit code is always 0 so a
reporting problem never fails a run. Standard library only.
"""
from __future__ import annotations

import json
import math
import sys


def parse(lines) -> tuple[str, float | None]:
    credits: float | None = None
    final: str | None = None
    chunks: list[str] = []
    for line in lines:
        try:
            ev = json.loads(line)
        except (ValueError, TypeError):
            continue
        if not isinstance(ev, dict):
            continue
        data = ev.get("data") if isinstance(ev.get("data"), dict) else {}
        kind = ev.get("type")
        if kind == "metadata":
            for m in data.get("meteringUsage") or []:
                v = m.get("value") if isinstance(m, dict) else None
                if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0 \
                        and (m.get("unit") in (None, "credit")):
                    credits = (credits or 0.0) + float(v)
        elif kind == "runFinished" and isinstance(data.get("finalText"), str):
            final = data["finalText"]
        elif kind == "sessionUpdate":
            u = data.get("update") if isinstance(data.get("update"), dict) else {}
            c = u.get("content") if isinstance(u.get("content"), dict) else {}
            if u.get("sessionUpdate") == "agent_message_chunk" and isinstance(c.get("text"), str):
                chunks.append(c["text"])
    return (final if final is not None else "".join(chunks)), credits


def fmt(credits: float | None) -> str:
    return "unknown" if credits is None else f"{credits:.2f}"


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print("usage: kiro_credits.py RUN.jsonl TEXT_OUT CREDITS_OUT", file=sys.stderr)
        return 0
    src, text_out, credits_out = argv[1:]
    try:
        with open(src, encoding="utf-8", errors="replace") as fh:
            text, credits = parse(fh)
    except OSError:
        text, credits = "", None
    with open(text_out, "w", encoding="utf-8") as fh:
        fh.write(text)
    with open(credits_out, "w", encoding="utf-8") as fh:
        fh.write(fmt(credits) + "\n")
    print(f"Kiro credits used: {fmt(credits)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
