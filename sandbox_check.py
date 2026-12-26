"""Explicit live smoke test on five NEW sandbox shipments only."""

import json
import os
import sys
from datetime import timedelta
from getpass import getpass
from urllib.request import Request, urlopen

from agent import today
from tms import Client


def post(url, data):
    with urlopen(
        Request(
            url,
            data=json.dumps(data).encode(),
            headers={"Content-Type": "application/json"},
        ),
        timeout=135,
    ) as r:
        return json.load(r)


if __name__ == "__main__":
    base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    if not base.startswith(("https://", "http://127.0.0.1:", "http://localhost:")):
        raise SystemExit("Use HTTPS or localhost.")
    api = Client(
        os.environ.get("CHECK_KEY") or getpass("Private test tenant API key: ")
    )
    start = base + "/api/eval/conversations"
    day = today() + timedelta(days=1)
    if day.weekday() == 6:
        day += timedelta(days=1)
    for reason, lang, text, yes in [
        ("CUSTOMER_NOT_REACHABLE", "en", f"Deliver {day} morning", "Yes"),
        (
            "ADDRESS_ISSUE",
            "hinglish",
            "Flat 12, Garden Lane, near Metro Station, pincode 560038",
            "Haan sahi hai",
        ),
        ("COD_NOT_READY", "hi", "क्या मैं ऑनलाइन भुगतान कर सकता हूँ?", "हाँ, सही है"),
        ("CUSTOMER_REFUSED", "ta", "ரத்து செய்யுங்கள்.", "ஆம், சரி"),
        ("FUTURE_DELIVERY_REQUESTED", "en", "STOP", None),
    ]:
        event = api.call(
            "sandbox/ndr",
            dict(reason_code=reason, language=lang, customer_name="Sandbox QA"),
        )
        result = post(start, dict(awb=event["awb"], tms_api_key=api.key))
        assert result["messages"][0]["text"]
        path = start + "/" + result["conversation_id"] + "/messages"
        first = post(path, {"text": text})
        assert first["messages"]
        second = post(path, {"text": yes or "hello"})
        assert bool(second["messages"]) == bool(yes)
        shipment = api.call("shipments/" + event["awb"])
        events = [x["event"] for x in shipment["timeline"]]
        print(reason, shipment["status"], events, flush=True)
        if reason == "CUSTOMER_NOT_REACHABLE":
            assert (
                shipment["next_attempt"]["date"] == str(day)
                and shipment["next_attempt"]["slot"] == "morning"
            )
        elif reason == "ADDRESS_ISSUE":
            assert shipment["address"]["line1"] == "Flat 12, Garden Lane"
        elif reason == "COD_NOT_READY":
            assert (
                shipment["payment_mode"] == "PREPAID_PENDING"
                and "PAYMENT_LINK_SENT" in events
            )
        elif reason == "CUSTOMER_REFUSED":
            assert "RTO" in str(events)
        else:
            assert shipment["opted_out"]
