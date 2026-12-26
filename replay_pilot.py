"""Download the official pilot pack in memory, verify it and replay locally."""

import hashlib
import io
import json
import zipfile
from urllib.request import urlopen

from agent import start
from evaluate import check

URL = "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797841775583-dellivery_pack_v1.1.zip"
DIGEST = "29a1c5287bb14d4022de9d16c6a749442c14733f60bb28daef99e2c5bc58c1fb"

if __name__ == "__main__":
    with urlopen(URL, timeout=40) as response:
        data = response.read(3_000_000)
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise SystemExit(
            "The pilot pack changed. Review the new version before running evaluate.py."
        )
    with zipfile.ZipFile(io.BytesIO(data)) as pack:
        events = [
            json.loads(line) for line in pack.read("ndr_events.jsonl").splitlines()
        ]
        rows = [
            json.loads(line)
            for line in pack.read("sample_conversations.jsonl").splitlines()
        ]
    opened = sum(start(e)["history"][-1]["kind"] == "agent" for e in events)
    print("NDR openings:", opened, "/", len(events))
    misses = [r["conversation_id"] for r in rows if not check(r)]
    print("Outcome checks:", len(rows) - len(misses), "/", len(rows))
    rescued = sum(
        r["gold"]["action"] in ("address_update", "prepaid", "reattempt")
        and r["conversation_id"] not in misses
        for r in rows
    )
    print("Simulated recovery actions:", rescued)
    if misses:
        raise SystemExit("Check these cases: " + ", ".join(misses))
