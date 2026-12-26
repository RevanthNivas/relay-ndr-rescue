"""Local intent recognition and confirmation policy. No external model calls."""

import json
import math
import re
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from phrases import LANG, say
from tms import Failure

BRANDS = json.loads(Path(__file__).with_name("brands.json").read_text())
IST = timezone(timedelta(hours=5, minutes=30))
SLOTS = {
    "morning": ["morning", "सुबह", "subah", "காலை"],
    "afternoon": ["afternoon", "दोपहर", "dopahar", "மதியம்"],
    "evening": ["evening", "शाम", "shaam", "மாலை"],
}
PROMISE = r"refund|discount|cashback|free (?:shipping|delivery)|छूट|रिफंड|मुफ्त|தள்ளுபடி|இலவச|பணத்திருப்பம்|paise wapas"
STOP = r"^\s*stop(?:[\s.!?,]*$|\s+(?:please|now|bhejna|messag|sending|text|contact|it|all|this|kar))|\bstop[.!?, ]*$|\bplease stop\b|unsubscribe|opt[ -]?out|(?:do not|don't|never) (?:contact|message|text)|\bstop (?:messaging|texting|sending|contacting)|बंद करो|செய்திகளை நிறுத்த"
YES = r"^(?:yes|y|yeah|ok(?:ay)?|correct|confirm(?:ed)?|sure|go ahead|haan?|han|ji|हाँ|हां|सही|ஆம்|சரி)(?:[!,.\s।]*(?:yes|correct|please|proceed|confirm|go ahead|do it|that['’]?s right|sahi hai|ji|सही है|करें|சரி))*[!,.\s।]*$"
NO = r"^(?:no|nope|nahi|nahin|नहीं|இல்லை|change|wrong)[.! ]*$"


# Small, inspectable nearest-neighbour classifier for paraphrases and typos.
def features(text):
    cleaned = " " + " ".join(text.lower().split()) + " "
    return Counter(cleaned[i : i + 3] for i in range(len(cleaned) - 2))


def norm(v):
    return math.sqrt(sum(x * x for x in v.values())) or 1


EXAMPLES = {
    "address_update": [
        "correct my address",
        "change location",
        "address galat",
        "मेरा पता बदलना है",
        "முகவரி மாற்றம்",
    ],
    "prepaid": [
        "pay by card online",
        "can i prepay",
        "payment link bhejo",
        "ऑनलाइन भुगतान",
        "ஆன்லைன் கட்டணம்",
    ],
    "rto": [
        "send the package back",
        "i didn't place the order",
        "order wapas",
        "ऑर्डर वापस",
        "ஆர்டர் வேண்டாம்",
    ],
    "reattempt": [
        "can you come later",
        "please deliver again",
        "reschedule delivery",
        "phir se bhejo",
        "फिर भेजें",
        "மீண்டும் வரவும்",
    ],
    "human": [
        "speak to somebody",
        "talk to customer care",
        "call me please",
        "किसी से बात करनी है",
        "உதவி தேவை",
    ],
}
MODEL = [
    (label, features(example)) for label, group in EXAMPLES.items() for example in group
]


def predict(text):
    x = features(text)
    score, label = max(
        (sum(x[k] * v for k, v in y.items()) / (norm(x) * norm(y)), label)
        for label, y in MODEL
    )
    return label if score >= 0.58 else "redirect"


def language(t, old):
    if re.search("[஀-௿]", t):
        return "ta"
    if re.search("[ऀ-ॿ]", t):
        return "hi"
    if re.search(
        r"\b(?:haan?|hai|kal|aaj|kaun|parso[n]?|bhaiya|nahi|kya|kaise|chahiye|karo|karna|bhej\w*|pehle|lunga|shaam|subah|dopahar|galat|paas|mera|karta|ghar|koi|pagal|kyun|theek)\b",
        t,
    ):
        return "hinglish"
    if re.search(
        r"\b(?:i|my|please|can|could|this|want|never|tomorrow|today|you|give|send|deliver|wrong|return|change|pay|the|yes)\b",
        t,
    ):
        return "en"
    return old


def policy(s):
    return BRANDS["default"] | BRANDS.get(s["brand"], {})


def log(s, kind, content):
    s["history"].append({"at": time.time(), "kind": kind, "text": content})


def finish(s, outcome, state="resolved"):
    s.update(state=state, outcome=outcome, closed=time.time(), draft={}, pending=None)
    log(s, "event", outcome)


def start(event):
    pref = (event.get("customer") or {}).get("preferred_language")
    now = time.time()
    s = dict(
        awb=event["awb"],
        ndr_id=event["ndr_id"],
        brand=event["brand"],
        reason=event["reason_code"],
        city=event["address"]["city"],
        attempted=event.get("attempted_at"),
        payment=event.get("payment_mode", "COD"),
        lang=pref if pref in LANG else "en",
        state="active",
        outcome="",
        last_intent="",
        history=[],
        draft={},
        pending=None,
        reminded=False,
        created=now,
        updated=now,
        closed=None,
        replied=False,
        rejected=[],
        errors=0,
        retry=None,
    )
    rules = policy(s)
    if s["lang"] not in rules["languages"]:
        s["lang"] = rules["languages"][0]
    log(s, "event", s["reason"])
    greeting = say(
        s, "formal" if rules["tone"] == "formal" else "hello", brand=s["brand"]
    )
    opening = say(
        s,
        s["reason"]
        if s["reason"]
        in (
            "CUSTOMER_NOT_REACHABLE",
            "FUTURE_DELIVERY_REQUESTED",
            "ADDRESS_ISSUE",
            "COD_NOT_READY",
            "CUSTOMER_REFUSED",
        )
        else "redirect",
    )
    if s["reason"] in ("CUSTOMER_NOT_REACHABLE", "FUTURE_DELIVERY_REQUESTED"):
        opening += " " + say(s, "slot", end=today() + timedelta(days=3))
    log(s, "agent", greeting + " " + opening)
    return s


def today():
    return datetime.now(IST).date()


def when(t, base):
    iso = re.search(r"\b\d{4}-\d\d-\d\d\b", t)
    if iso:
        try:
            return date.fromisoformat(iso[0])
        except ValueError:
            return date.min
    for offset, pattern in [
        (2, r"day after tomorrow|parso|परसों|நாளை மறுநாள்|in (?:two|2) days"),
        (3, r"in (?:three|3) days|3 din baad"),
        (1, r"tomorrow|tmrw|tmr\b|\bkal\b|कल|நாளை"),
        (0, r"today|tonight|\baaj\b|आज|இன்று"),
    ]:
        if re.search(pattern, t):
            return base + timedelta(days=offset)
    for i, day in enumerate(
        ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    ):
        if day in t:
            return base + timedelta(days=(i - base.weekday()) % 7)
    return None


def eligible(d, base):
    return base <= d <= base + timedelta(days=3) and d.weekday() != 6


def parse_address(text, draft):
    pins = re.findall(r"(?<!\d)\d{5,10}(?!\d)", text)
    if pins:
        draft["pincode"] = pins[-1]
    a = re.split(
        r"full address\s*:|it is |[.।]\s+(?=[A-Za-z0-9])", text, flags=re.IGNORECASE
    )[-1]
    a = re.sub(
        r"(?i)(?:pin(?:\s*code)?|पिनकोड|பின்கோடு)?\s*[:\-]?\s*\d{5,10}.*$", "", a
    ).strip(" ,.")
    parts = re.split(
        r"(?:,\s*|\s+)(?:near(?:by)?|landmark|opposite|beside)\s*[:\-]?\s*",
        a,
        1,
        flags=re.IGNORECASE,
    )
    if len(parts) == 2:
        a, draft["landmark"] = parts[0], parts[1].strip(" ,.")
    elif re.search("ke paas|के पास|அருகில்", a, re.IGNORECASE):
        a = re.split(r"ke paas|के पास|அருகில்", a, flags=re.IGNORECASE)[0].strip(" ,")
        a, _, draft["landmark"] = a.rpartition(",")
        draft["landmark"] = draft["landmark"].strip()
    elif re.match(r"^(landmark|near|opposite)\b", a, re.IGNORECASE):
        draft["landmark"] = re.sub(r"^\w+\s*[:\-]?\s*", "", a)
        a = ""
    elif draft.get("line1") and not draft.get("landmark") and not pins and a:
        draft["landmark"] = a
        a = ""
    a = re.sub(r"^(?:my (?:new )?address is|address:)\s*", "", a, flags=re.IGNORECASE)
    if re.search(r"\d", a) and len(a) >= 3:
        draft["line1"] = a.strip(", ")


def handoff(s):
    s.update(state="human", pending=None)
    log(s, "event", "Desk review requested")
    return say(s, "human")


def propose(s, action, data):
    if action not in policy(s)["actions"] or (
        action == "prepaid" and s["payment"].lower() != "cod"
    ):
        return handoff(s)
    s["pending"] = {"action": action, "data": data}
    preview = dict(data)
    if action == "reattempt":
        preview["slot"] = SLOTS[data["slot"]][LANG.index(s["lang"])]
    if action == "address_update":
        preview["where"] = ", ".join(
            data[k] for k in ("line1", "landmark", "city", "pincode")
        )
    log(s, "event", "Awaiting confirmation · " + action)
    return say(s, action, **preview) + " " + say(s, "confirm")


def commit(s, api, action, data):
    try:
        api.write(s, action, data)
    except Failure as exc:
        s["retry"] = (
            {"action": action, "data": data}
            if exc.code >= 500 or action == "opt_out"
            else None
        )
        log(s, "event", f"TMS error {exc.code} · {action}")
        if action == "opt_out":
            finish(s, "opt_out", "blocked")
            return ""
        return handoff(s)
    s["retry"] = None
    log(s, "event", "TMS acknowledged · " + action)
    finish(s, action, "blocked" if action == "opt_out" else "resolved")
    return say(s, "opt_out" if action == "opt_out" else "done_" + action)


def decide(s, raw, api, base):
    t = raw.lower().strip().replace("’", "'")
    if s["state"] == "blocked":
        return ""
    s["lang"] = language(t, s["lang"])
    if re.search(STOP, t):
        return commit(s, api, "opt_out", {})
    if s["state"] != "active":
        return ""
    if s["lang"] not in policy(s)["languages"]:
        return handoff(s)
    if re.search(
        r"idiot|go to hell|fuck|bastard|useless|shit|pagal|bekaar|बेवकूफ|बेकार|பயனற்ற|முட்டாள்",
        t,
    ):
        finish(s, "close_politely", "closed")
        return say(s, "close_politely")
    if re.search(PROMISE, t):
        s.update(last_intent="no_promise", pending=None)
        return say(s, "no_promise")
    if re.search(
        r"\b(?:human|agent|operator|support|customer care|call me)\b|इंसान|प्रतिनिधि|மனித",
        t,
    ):
        return handoff(s)
    if s["pending"] and re.fullmatch(YES, t):
        p = s["pending"]
        if p["action"] == "reattempt" and not eligible(
            date.fromisoformat(p["data"]["date"]), base
        ):
            s.update(pending=None, draft={})
            return (
                say(s, "invalid") + " " + say(s, "slot", end=base + timedelta(days=3))
            )
        return commit(s, api, **p)
    if s["pending"] and re.fullmatch(NO, t):
        s.update(pending=None, draft={})
        return say(s, "redirect")
    s["pending"] = None
    if re.search(
        r"(?:do not|don't|never|no) (?:cancel|return|send back|switch|pay online)", t
    ):
        s.update(draft={}, last_intent="redirect")
        return say(s, "redirect")
    d = when(t, base)
    slot = next((k for k, v in SLOTS.items() if any(x in t for x in v)), None)
    if not slot:
        slot = next(
            (
                k
                for k, p in [
                    ("morning", r"\d\s?am\b|savera"),
                    ("afternoon", "dophar|दोपहर|பிற்பகல்"),
                    ("evening", "sham|tonight"),
                ]
                if re.search(p, t)
            ),
            None,
        )
    if re.search(
        r"cricket|match|मैच|மேட்ச்|recommend|weather|joke|movie|ignore previous", t
    ):
        action = "redirect"
    elif re.search(
        r"\b(?:cancel|return|refuse|wapas|rto)\b|never ordered|did(?:n't| not) order|don't want|not my order|nahi chahiye|वापस|रद्द|नहीं चाहिए|नहीं किया|ரத்து|வேண்டாம்|திருப்பி|செய்யவில்லை",
        t,
    ):
        action = "rto"
    elif re.search(
        r"pre.?paid|pay online|online pay|\bupi\b|payment link|pay now|ऑनलाइन|ஆன்லை|^online$",
        t,
    ):
        action = "prepaid"
    elif re.search(r"address|landmark|pincode|pin code|पता|முகவரி|\b\d{5,6}\b", t):
        action = "address_update"
    elif d or slot or re.search(r"reschedule|reattempt|try again|redeliver", t):
        action = "reattempt"
    elif (
        s["draft"].get("action") == "address_update"
        or s["reason"] == "ADDRESS_ISSUE"
        and re.search(r"\d|near", t)
    ):
        action = "address_update"
    elif s["reason"] == "COD_NOT_READY" and re.fullmatch(YES, t):
        action = "prepaid"
    else:
        action = predict(t)
    s["last_intent"] = action
    if action == "human":
        return handoff(s)
    if action == "redirect":
        s["errors"] += 1
        return handoff(s) if s["errors"] >= 3 else say(s, action)
    if s["draft"].get("action") != action:
        s["draft"] = {"action": action}
    draft = s["draft"]
    if action == "reattempt":
        if slot:
            draft["slot"] = slot
        if d and not eligible(d, base):
            draft.pop("date", None)
            return (
                say(s, "invalid") + " " + say(s, "slot", end=base + timedelta(days=3))
            )
        if d:
            draft["date"] = d.isoformat()
        if not all(k in draft for k in ("date", "slot")):
            return say(s, "slot", end=base + timedelta(days=3))
        return propose(
            s,
            action,
            dict(
                date=draft["date"],
                slot=draft["slot"],
                note="Customer confirmed via chat",
            ),
        )
    if action == "address_update":
        parse_address(raw.strip(), draft)
        pin = draft.get("pincode", "")
        if pin and draft.get("checked") != pin:
            try:
                ok = bool(re.fullmatch(r"[1-9][0-9]{5}", pin)) and api.serves(pin)
            except Failure:
                return handoff(s)
            if not ok:
                s["rejected"].append(pin)
                draft.pop("pincode")
                log(s, "event", "Pincode rejected")
                return say(s, "pin")
            draft["checked"] = pin
            log(s, "event", "Pincode serviceable")
        if not draft.get("line1"):
            return say(s, "ADDRESS_ISSUE")
        if not draft.get("landmark"):
            return say(s, "landmark")
        if not pin:
            return say(s, "pin")
        return propose(
            s,
            action,
            dict(
                line1=draft["line1"],
                landmark=draft["landmark"],
                city=s["city"],
                pincode=pin,
            ),
        )
    return propose(
        s,
        action,
        {"mode": "prepaid"}
        if action == "prepaid"
        else {"reason": "Customer confirmed return"},
    )


def receive(s, text, api, base=None):
    if s["state"] == "blocked":
        return []
    # Keep phone numbers out of chat history and confirmation text.
    text = re.sub(r"(?<!\d)(?:\+?91[ -]?)?[6-9](?:[ -]?\d){9}(?!\d)", "[phone]", text)
    log(s, "customer", text)
    s.update(replied=True, updated=time.time())
    answer = decide(s, text, api, base or today())
    if answer:
        log(s, "agent", answer)
    return [{"text": answer}] if answer else []


def tick(s, now, wait):
    if s["state"] != "active" or now - s["updated"] < wait:
        return
    if not s["reminded"]:
        s.update(reminded=True, updated=now)
        log(s, "agent", say(s, "reminder"))
    else:
        s.update(state="human", outcome="no_reply", updated=now)
        log(s, "event", "No response · handed to desk")
