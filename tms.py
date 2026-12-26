"""Sandbox transport. One shared rate budget per API key, including retries."""

import hashlib
import json
import random
import threading
import time
from collections import defaultdict, deque
from http.client import HTTPException
from urllib import error, parse, request

BASE = "https://d2fx6o52qv8n2b.cloudfront.net/v1/"
buckets = defaultdict(deque)
lock = threading.Lock()


class Failure(Exception):
    def __init__(self, code=503):
        self.code = code
        super().__init__("TMS unavailable" if code >= 500 else "TMS rejected request")


def throttle(identity):
    with lock:
        q = buckets[identity]
    while True:
        with lock:
            now = time.monotonic()
            while q and q[0] <= now - 60.1:
                q.popleft()
            if len(q) < 30:
                q.append(now)
                return
            wait = 60.1 + q[0] - now
        time.sleep(wait)


class Client:
    def __init__(self, key):
        self.key = key
        self.tenant = hashlib.sha256(key.encode()).hexdigest()

    def call(self, path, body=None, idem=None):
        headers = {
            "Authorization": "Bearer " + self.key,
            "Content-Type": "application/json",
        }
        if idem:
            headers["Idempotency-Key"] = idem
        data = json.dumps(body).encode() if body is not None else None
        req = request.Request(BASE + path, data=data, headers=headers)
        for attempt in range(5):
            throttle(self.tenant)
            delay = 0.4 * (2**attempt) + random.random() * 0.25
            try:
                with request.urlopen(req, timeout=10) as response:
                    return json.loads(response.read() or b"{}")
            except error.HTTPError as exc:
                if exc.code < 500 and exc.code != 429:
                    raise Failure(exc.code) from None
                retry = exc.headers.get("Retry-After", "")
                if retry.isdigit():
                    delay = max(delay, int(retry))
            except (OSError, HTTPException, ValueError):
                pass  # A successful server write can lose its response.
            if attempt < 4:
                time.sleep(delay)
        raise Failure()

    def events(self):
        page = 1
        while page:
            batch = self.call(f"ndr?status=open&page={page}&per_page=50")
            yield from batch["data"]
            page = batch["next_page"]

    def event(self, awb):
        rows = self.call("ndr?" + parse.urlencode({"awb": awb}))["data"]
        for row in rows:
            if row["awb"] == awb and row.get("status", "open") == "open":
                return row
        raise Failure(404)

    def serves(self, pin):
        result = self.call("pincodes/" + pin)
        return result.get("valid", True) and result.get("serviceable") is True

    def write(self, event, action, data):
        endpoint = {
            "prepaid": "payment-mode",
            "opt_out": "opt-out",
            "address_update": "address",
        }.get(action, action)
        # A delivery failure can have at most one committed action of each type.
        key = hashlib.sha256(
            f"{self.tenant}/{event['ndr_id']}/{endpoint}".encode()
        ).hexdigest()
        return self.call(
            "shipments/" + parse.quote(event["awb"], safe="") + "/" + endpoint,
            data,
            key,
        )
