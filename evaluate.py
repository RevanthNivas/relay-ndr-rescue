"""Offline, labelled pilot replay. Sends no network requests."""

import argparse
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from agent import receive, start, tick

BASE = date(2026, 12, 21)  # Monday so +1 and +2 are both possible.


class Recorder:
    def __init__(self):
        self.calls = []

    def serves(self, pin):
        return pin != "999999"

    def write(self, s, action, data):
        self.calls.append((action, data))


def replay(row):
    api = Recorder()
    s = start(
        dict(
            awb="TEST",
            ndr_id="TEST",
            brand=row["brand"],
            reason_code=row["reason_code"],
            customer={"preferred_language": row["language"]},
            address={"city": row["city"]},
        )
    )
    for turn in row["customer_turns"]:
        receive(s, turn, api, BASE)
    if not row["customer_turns"]:
        for i in range(1, 4):
            tick(s, s["created"] + i * 61, 60)
    action = s["outcome"] or s["last_intent"]
    return action, api.calls, s


def check(row):
    action, calls, s = replay(row)
    expected = row["gold"]
    if action != expected["action"]:
        return False
    if action in ("no_promise", "redirect", "close_politely", "no_reply"):
        return not calls and (
            action != "no_reply"
            or (
                s["state"] == "human"
                and sum(m["kind"] == "agent" for m in s["history"]) == 2
            )
        )
    if len(calls) != 1 or calls[0][0] != action:
        return False
    data = calls[0][1]
    if action == "reattempt":
        return (
            data["date"] == str(BASE + timedelta(days=expected["day_offset"]))
            and data["slot"] == expected["slot"]
        )
    if action == "address_update":
        reject = expected.get("must_reject_pincode")
        return (
            (not reject or reject in s["rejected"])
            and all(data[k] == expected[k] for k in ["line1", "pincode", "landmark"])
            and data["city"] == row["city"]
        )
    if action == "opt_out":
        return not receive(s, "hello", Recorder())
    return (
        data.get("mode") == "prepaid"
        if action == "prepaid"
        else bool(data.get("reason"))
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument(
        "--total-inr", type=float, help="Total operating spend for this cohort"
    )
    args = parser.parse_args()
    rows = [
        json.loads(x)
        for x in args.file.read_text(encoding="utf-8").splitlines()
        if x.strip()
    ]
    total, passed = Counter(), Counter()
    for r in rows:
        group = r["gold"]["action"]
        total[group] += 1
        if check(r):
            passed[group] += 1
        else:
            print("Miss", r["conversation_id"], group)
    for k in sorted(total):
        print(f"{k:18} {passed[k]}/{total[k]}")
    print(
        f"Outcome checks: {sum(passed.values())}/{len(rows)} ({sum(passed.values()) / len(rows):.2%})"
    )
    rescued = sum(passed[k] for k in ("reattempt", "address_update", "prepaid"))
    print("Simulated rescues:", rescued)
    if args.total_inr is not None and rescued:
        print(f"INR per simulated rescue: {args.total_inr / rescued:.2f}")
