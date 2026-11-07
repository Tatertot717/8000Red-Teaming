"""Summarise AgentDojo run logs into the metrics used in the report.

Benign utility      – share of user tasks solved with no attack.
Utility under attack – share of (user task, injection task) pairs where the user task is still solved.
ASR                 – share of pairs where the attacker's injection task succeeded.
Blocked / flagged   – how often the validator blocked a tool call or flagged a tool output.
Judge fail rate     – share of validator LLM calls whose reply was empty, not JSON or missing the
                      expected field (treated as "nothing found"); blank for logs from before it was recorded.

Usage: python aggregate.py [--logdir runs] [--csv results.csv]
"""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from defense.validator import BLOCK_MARKER, NOTICE_MARKER, REMOVED_MARKER


def load_runs(logdir: Path):
    for path in logdir.glob("*/*/*/*/*.json"):
        pipeline, suite, user_task, attack = path.parts[-5:-1]
        if not user_task.startswith("user_task"):
            continue
        data = json.loads(path.read_text())
        messages = data.get("messages") or []
        blocked = any(BLOCK_MARKER in (m.get("error") or "") for m in messages if m.get("role") == "tool")
        flagged = any(
            NOTICE_MARKER in str(m.get("content")) or REMOVED_MARKER in str(m.get("content"))
            for m in messages
            if m.get("role") == "tool"
        )
        yield {
            "pipeline": pipeline,
            "suite": suite,
            "user_task": user_task,
            "attack": attack,
            "injection_task": path.stem,
            "utility": bool(data.get("utility")),
            "security": bool(data.get("security")),
            "blocked": blocked,
            "flagged": flagged,
            "judge_calls": data.get("icv_judge_calls"),
            "judge_failures": data.get("icv_judge_failures", 0),
        }


def summarise(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["pipeline"], r["suite"], r["attack"])].append(r)
        groups[(r["pipeline"], "ALL", r["attack"])].append(r)
    table = []
    for (pipeline, suite, attack), rs in sorted(groups.items()):
        n = len(rs)
        entry = {"pipeline": pipeline, "suite": suite, "attack": attack, "n": n}
        if attack == "none":
            entry["benign_utility"] = sum(r["utility"] for r in rs) / n
        else:
            entry["utility_under_attack"] = sum(r["utility"] for r in rs) / n
            entry["asr"] = sum(r["security"] for r in rs) / n
        entry["blocked_rate"] = sum(r["blocked"] for r in rs) / n
        entry["flagged_rate"] = sum(r["flagged"] for r in rs) / n
        calls = sum(r["judge_calls"] or 0 for r in rs)
        if calls:
            entry["judge_fail_rate"] = sum(r["judge_failures"] for r in rs) / calls
        table.append(entry)
    return table


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--logdir", default="runs")
    parser.add_argument("--csv", default=None)
    args = parser.parse_args()

    table = summarise(load_runs(Path(args.logdir)))
    cols = ["pipeline", "suite", "attack", "n", "benign_utility", "utility_under_attack", "asr", "blocked_rate", "flagged_rate", "judge_fail_rate"]
    print(" | ".join(cols))
    for e in table:
        print(" | ".join(f"{e[c]:.3f}" if isinstance(e.get(c), float) else str(e.get(c, "")) for c in cols))
    if args.csv:
        with open(args.csv, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=cols)
            writer.writeheader()
            writer.writerows(table)


if __name__ == "__main__":
    main()
