"""Relay web service. Use a single worker for process-level locks and rate limits."""

import hmac
import json
import os
import secrets
import sqlite3
import statistics
import threading
import time
from contextlib import asynccontextmanager, closing
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import agent
from phrases import say
from tms import Client, Failure

ROOT = Path(__file__).parent
KEY = os.getenv("TMS_API_KEY", "")
TOKEN = os.getenv("OPS_TOKEN", "")
EVAL = os.getenv("ENABLE_EVAL", "0") == "1"
DEMO = os.getenv("DEMO_MODE", "0" if KEY else "1") == "1"
DB = os.getenv("DB_PATH", "demo.db" if DEMO and not EVAL and not KEY else "relay.db")
WAIT = int(os.getenv("REMINDER_SECONDS", "1800"))
COST = float(os.getenv("COHORT_INR", "0"))
keys = {}
locks = [threading.RLock() for i in range(257)]
poll_status = {"last_sync": None, "status": "Demo" if DEMO else "Waiting"}
stop = threading.Event()


class Demo:
    tenant = "demo"

    def serves(self, pin):
        return pin != "999999"

    def write(self, s, action, data):
        return {"demo": True}


def connect():
    return sqlite3.connect(DB, timeout=10)


def init():
    with closing(connect()) as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute(
            "CREATE TABLE IF NOT EXISTS chats (id TEXT PRIMARY KEY,tenant TEXT,ndr TEXT,awb TEXT,edited REAL,body TEXT, UNIQUE(tenant,ndr))"
        )
        c.execute("CREATE INDEX IF NOT EXISTS shipment ON chats(tenant,awb)")
        c.commit()


def store(s):
    with closing(connect()) as c:
        c.execute(
            "UPDATE chats SET edited=?,body=? WHERE id=?",
            (time.time(), json.dumps(s, ensure_ascii=False), s["id"]),
        )
        c.commit()


def fetch(cid):
    with closing(connect()) as c:
        row = c.execute("SELECT body FROM chats WHERE id=?", (cid,)).fetchone()
    if not row:
        raise HTTPException(404, "Conversation not found")
    return json.loads(row[0])


def stripe(x):
    return locks[hash(x) % len(locks)]


def begin(api, e):
    with stripe((api.tenant, e["awb"])), closing(connect()) as c:
        row = c.execute(
            "SELECT body FROM chats WHERE tenant=? AND ndr=?", (api.tenant, e["ndr_id"])
        ).fetchone()
        if row:
            return json.loads(row[0])
        s = agent.start(e)
        s.update(id=secrets.token_urlsafe(24), tenant=api.tenant, contacted=True)
        if c.execute(
            """SELECT 1 FROM chats WHERE tenant=? AND awb=? AND
                       json_extract(body,'$.state')='blocked'""",
            (api.tenant, e["awb"]),
        ).fetchone():
            s.update(state="blocked", outcome="opt_out", history=[], contacted=False)
        c.execute(
            "INSERT INTO chats VALUES(?,?,?,?,?,?)",
            (s["id"], api.tenant, s["ndr_id"], s["awb"], s["updated"], json.dumps(s)),
        )
        c.commit()
        return s


def transport(s):
    if s["tenant"] == "demo":
        return Demo()
    key = keys.get(s["tenant"])
    if not key:
        raise HTTPException(
            409, "Reconnect the sandbox by starting the conversation with its key."
        )
    return Client(key)


def send(cid, text):
    with stripe(cid):
        s = fetch(cid)
        if not text.strip():
            raise HTTPException(422, "Empty message")
        replies = agent.receive(s, text, transport(s))
        store(s)
        return {"messages": replies}


def sample_cases():
    return [
        ("Wakefit", "CUSTOMER_NOT_REACHABLE", "en"),
        ("boAt", "ADDRESS_ISSUE", "hinglish"),
        ("Plum", "COD_NOT_READY", "hi"),
        ("Mamaearth", "CUSTOMER_REFUSED", "ta"),
        ("Bewakoof", "FUTURE_DELIVERY_REQUESTED", "en"),
        ("Wakefit", "ADDRESS_ISSUE", "en"),
        ("boAt", "COD_NOT_READY", "en"),
        ("Plum", "CUSTOMER_NOT_REACHABLE", "en"),
    ]


def seed():
    for i, (brand, reason, lang) in reversed(list(enumerate(sample_cases()))):
        event = dict(
            awb=f"DLV{842301 + i}",
            ndr_id=f"DEMO{i}",
            brand=brand,
            reason_code=reason,
            customer={"preferred_language": lang},
            address={"city": "Bengaluru"},
        )
        s = begin(Demo(), event)
        if s.get("seeded"):
            continue
        s["seeded"] = True
        if i == 4:
            agent.receive(s, "Could I talk to a human?", Demo())
        if i == 6:
            agent.receive(s, "Can I pay online?", Demo())
            agent.receive(s, "Yes", Demo())
        if i == 7:
            agent.receive(s, "Return it please", Demo())
            agent.receive(s, "Confirm", Demo())
        if i in (6, 7):
            s["created"] -= 300 * i
        store(s)


def poll():
    api = Client(KEY)
    while not stop.is_set():
        poll_status["status"] = "Syncing"
        try:
            for e in api.events():
                if stop.is_set():
                    return
                begin(api, e)
            poll_status.update(last_sync=time.time(), status="Connected")
        except (Failure, KeyError, TypeError):
            poll_status["status"] = "Sync failed · retrying"
        stop.wait(max(30, int(os.getenv("POLL_SECONDS", "300"))))


def maintenance():
    while not stop.wait(min(15, max(1, WAIT // 3))):
        with closing(connect()) as c:
            ids = c.execute(
                """SELECT id FROM chats WHERE (json_extract(body,'$.state')='active'
                        AND json_extract(body,'$.updated')<=?) OR json_extract(body,'$.retry.action')='opt_out'""",
                (time.time() - WAIT,),
            ).fetchall()
        for (cid,) in ids:
            with stripe(cid):
                s = fetch(cid)
                if (
                    s["state"] == "blocked"
                    and s.get("retry")
                    and time.time() - s["updated"] > 60
                ):
                    if s["tenant"] in keys:
                        agent.commit(s, transport(s), "opt_out", {})
                        s["updated"] = time.time()
                else:
                    agent.tick(s, time.time(), WAIT)
                store(s)


@asynccontextmanager
async def lifespan(app):
    if (
        KEY
        or EVAL
        or not DEMO
        or os.getenv("HOST", "127.0.0.1") not in ("127.0.0.1", "localhost")
    ) and len(TOKEN) < 16:
        raise RuntimeError("Set a private OPS_TOKEN of at least 16 characters.")
    stop.clear()
    init()
    if DEMO:
        seed()
    if KEY:
        keys[Client(KEY).tenant] = KEY
        threading.Thread(target=poll, daemon=True).start()
    threading.Thread(target=maintenance, daemon=True).start()
    yield
    stop.set()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Check required fields and message length."}, 422)


@app.exception_handler(Failure)
async def failed(request, exc):
    status = exc.code if exc.code in (401, 403, 404, 422) else 503
    return JSONResponse(
        {"detail": "TMS lookup failed. Check sandbox key and open AWB."}, status
    )


def auth(authorization: str = Header(default="")):
    if TOKEN and not hmac.compare_digest(
        authorization.encode(), ("Bearer " + TOKEN).encode()
    ):
        raise HTTPException(401, "Desk sign-in required")


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=1500)


class Start(BaseModel):
    awb: str = Field(pattern="^[A-Za-z0-9_-]{1,80}$")
    tms_api_key: str = Field(pattern="^[!-~]{6,256}$")


@app.post("/api/eval/conversations")
def evaluate_start(body: Start):
    if not EVAL:
        raise HTTPException(404)
    api = Client(body.tms_api_key)
    e = api.event(body.awb)
    keys[api.tenant] = api.key
    s = begin(api, e)
    opening = (
        [{"text": m["text"]} for m in s["history"] if m["kind"] == "agent"][:1]
        if s["state"] == "active"
        else []
    )
    return {"conversation_id": s["id"], "messages": opening}


@app.post("/api/eval/conversations/{cid}/messages")
def evaluate_turn(cid: str, body: Message):
    if not EVAL:
        raise HTTPException(404)
    return send(cid, body.text)


@app.get("/")
@app.get("/chat")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/health")
def health():
    return {"ok": True, "eval_enabled": EVAL, "demo": DEMO}


def messages(s):
    return [m for m in s["history"] if m["kind"] != "event"]


@app.get("/api/chat/{cid}")
def display(cid: str):
    s = fetch(cid)
    return dict(brand=s["brand"], history=messages(s), state=s["state"], lang=s["lang"])


@app.post("/api/chat/{cid}")
def message(cid: str, body: Message):
    return send(cid, body.text)


refresh_lock = threading.Lock()


@app.post("/api/desk/refresh", dependencies=[Depends(auth)])
def refresh_tickets():
    """Only an explicit desk click may add local examples. Never write to TMS."""
    with refresh_lock, closing(connect()) as c:
        if c.execute("SELECT 1 FROM chats WHERE tenant!='demo' LIMIT 1").fetchone():
            return {"created": []}
        count = c.execute("SELECT COUNT(*) FROM chats WHERE tenant='demo'").fetchone()[
            0
        ]
        created = []
        # Bound the sample pool. After that, the client rotates existing cases.
        for index in range(min(3, 60 - count)):
            cases = sample_cases()
            brand, reason, lang = cases[(count + index) % len(cases)]
            code = secrets.token_hex(5).upper()
            event = dict(
                awb="DEMO-" + code,
                ndr_id="SAMPLE-" + code,
                brand=brand,
                reason_code=reason,
                customer={"preferred_language": lang},
                address={
                    "city": ("Bengaluru", "Chennai", "Pune", "Mumbai")[
                        (count + index) % 4
                    ]
                },
            )
            created.append(begin(Demo(), event)["id"])
        return {"created": created}


@app.get("/api/desk", dependencies=[Depends(auth)])
def desk():
    with closing(connect()) as c:
        # Hide the sample pool as soon as sandbox shipments are available.
        samples = not c.execute(
            "SELECT 1 FROM chats WHERE tenant!='demo' LIMIT 1"
        ).fetchone()
        rows = c.execute(
            """SELECT id,awb,json_extract(body,'$.brand','$.reason','$.lang','$.state','$.outcome',
                    '$.created','$.closed','$.replied','$.updated','$.pending.action','$.attempted','$.contacted')
                    FROM chats WHERE (tenant='demo')=? ORDER BY edited DESC""",
            (samples,),
        ).fetchall()
    fields = [
        "brand",
        "reason",
        "lang",
        "state",
        "outcome",
        "created",
        "closed",
        "replied",
        "updated",
        "pending",
        "attempted",
        "contacted",
    ]
    items = [dict(id=i, awb=a, **dict(zip(fields, json.loads(b)))) for i, a, b in rows]
    times = [s["closed"] - s["created"] for s in items if s["state"] == "resolved"]
    rescued = sum(
        s["outcome"] in ("reattempt", "address_update", "prepaid") for s in items
    )
    contacted = sum(x.get("contacted", True) for x in items)
    delays = [
        x["created"]
        - datetime.fromisoformat(x["attempted"].replace("Z", "+00:00")).timestamp()
        for x in items
        if x["attempted"] and x["contacted"]
    ]
    within = sum(d <= 1800 for d in delays)
    return dict(
        items=items,
        mode={
            **poll_status,
            "samples": samples,
            "can_sample": samples and len(items) < 60,
        },
        metrics=dict(
            contacted=contacted,
            measured=len(delays),
            within=within,
            resolved=len(times),
            rescued=rescued,
            percent=round(100 * rescued / max(1, contacted), 1),
            median=statistics.median(times) if times else None,
            cost=round(COST / rescued, 2) if COST and rescued and not samples else None,
        ),
    )


@app.get("/api/desk/{cid}", dependencies=[Depends(auth)])
def details(cid: str):
    s = fetch(cid)
    for m in s["history"]:
        if m["kind"] == "customer":
            m["audit"] = "Customer message received"
        elif m["kind"] != "event":
            m["audit"] = (
                "Reply sent" if m["kind"] == "desk" else "Assistant message sent"
            )
    return {
        k: s[k]
        for k in (
            "id",
            "awb",
            "brand",
            "city",
            "reason",
            "lang",
            "history",
            "state",
            "outcome",
            "reminded",
            "attempted",
        )
    } | dict(retry=bool(s["retry"]), demo=s["tenant"] == "demo")


@app.post("/api/desk/{cid}/{command}", dependencies=[Depends(auth)])
def control(cid: str, command: str):
    with stripe(cid):
        s = fetch(cid)
        if command == "take" and s["state"] == "active":
            s.update(state="human")
            agent.log(s, "event", "Desk took over")
        elif command == "retry" and s.get("retry") and s["state"] == "human":
            p = s["retry"]
            answer = agent.commit(s, transport(s), **p)
            if answer and not s["retry"]:
                agent.log(s, "agent", answer)
        elif s["state"] == "human" and not s.get("retry"):
            if command == "resume":
                s.update(state="active", outcome="", pending=None, errors=0)
                agent.log(s, "event", "Automation resumed")
                agent.log(s, "agent", say(s, "redirect"))
            elif command == "close":
                agent.finish(s, "desk_closed", "closed")
            elif command in (
                "slot",
                "ADDRESS_ISSUE",
                "redirect",
                "human",
                "no_promise",
            ):
                agent.log(
                    s, "desk", say(s, command, end=agent.today() + timedelta(days=3))
                )
            else:
                raise HTTPException(400, "Choose an approved reply")
        else:
            raise HTTPException(409, "Action unavailable")
        s["updated"] = time.time()
        store(s)
    return {"ok": True}
