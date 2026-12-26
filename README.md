# Relay — Dellivery NDR recovery desk

Relay handles non-delivery reports (NDRs) from a transport management system (TMS). It combines a multilingual customer web chat, confirmed shipment changes and a live desk for operators. The backend runs on Python 3.12, FastAPI and SQLite. The browser uses plain JavaScript and CSS. No paid AI key is needed.

**Start here.** Read [the submission checklist](SUBMIT.md), [discovery note](docs/discovery.md) and [test report](docs/verification.md).

## Run the local demo

On Windows with Python 3.12 installed, extract the entire folder, run `start_windows.bat` and keep its terminal open. For manual setup from the project folder, run the following commands.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

On macOS or Linux, use the following commands.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

Open [the desk](http://127.0.0.1:8000). The default loopback demo has eight synthetic chats and simulates writes. Select an active shipment, click **Open customer chat**, type a request and confirm. Switch back to see the update within four seconds. Use **Take over** to pause automation and send an approved response. **Resume bot** returns control. A closed or opted-out case cannot be reopened through the desk.

Use two windows during a demo. Try these requests on different active shipments.

| Customer message | What to show |
| --- | --- |
| Deliver tomorrow evening | If tomorrow is Sunday, choose day after tomorrow. Check the proposed date and send Yes. |
| Flat 12, Lake Road, near Metro Station, 999999 | The demo rejects that PIN. Send 560038, check the address and confirm. |
| क्या मैं ऑनलाइन भुगतान कर सकता हूँ? | Confirm with हाँ. A payment link is pending. |
| ரத்து செய்யுங்கள் | Confirm the proposed return with ஆம். |
| STOP | Acknowledged once. Later messages receive no bot reply. |

## Design and implementation

```mermaid
flowchart TD
    A[TMS open NDR pages] --> B[Deduplicate and open chat]
    H[Evaluation start by AWB] --> B
    B --> C[Private web chat]
    C --> D[Local intent and slot extraction]
    D --> E{Customer confirmed?}
    E -->|Needs details| C
    E -->|Confirmed| F[Idempotent TMS write]
    D -->|Exception or silence| G[Operations desk]
    F --> I[SQLite timeline]
    G --> I
    G -->|Staff reply| C
    I --> J[Live metrics]
```

- **M1** — [Discovery](docs/discovery.md) captures the workflow, explicit assumptions and targets.
- **M2** — `tms.py` follows next_page, shares a rolling 30-request budget per key, respects numeric Retry-After and retries network failures and 5xx responses with exponential backoff and jitter. A stable key per tenant, NDR and action protects retries even after a response is lost.
- **M3** — `agent.py` uses language detection, explicit safety rules, date parsing, structured fields and a local character-trigram nearest-neighbour classifier for paraphrases. Low-confidence input is redirected, then escalated. `phrases.py` holds approved text in English, Hindi, Hinglish and Tamil. There is no external LLM.
- **M4** — Each conversation stores its current draft, confirmation, events and outcome. The API waits for synchronous writes. On ambiguous failures the desk can retry the same confirmed action. Opt-out blocks locally even when the TMS is unavailable and retries in the background.
- **M5** — `app.py` and `static/` provide search, status filtering, shipment timelines, chat, approved operator replies and automatic refresh. A paused bot leaves new replies for the desk.
- **M6** — The service discards source phone and name fields, masks common Indian mobile numbers in incoming messages and disables Uvicorn access logs. Timeline entries omit message bodies. Confirmed addresses and chat text remain in private SQLite state for the conversation. Never log request bodies, bearer links, keys or database content. Anyone holding a customer chat URL can use that chat. Use sandbox data only.
- **G1/G2** — See [verification](docs/verification.md) for replay and costs. Edit `brands.json` for allowed actions, languages and tone, then restart. Language codes are en, hi, hinglish and ta. Keep STOP enabled for everyone.

## Evaluator contract

Set `ENABLE_EVAL=1` and a private `OPS_TOKEN` of at least 16 characters. The two routes use the supplied sandbox key and operate independently of the desk token. Disabled routes reject valid requests with HTTP 404. The desk requires the token in hosted mode.

```http
POST /api/eval/conversations
Content-Type: application/json

{"awb":"<open shipment AWB>","tms_api_key":"<evaluator tenant key>"}
```

```json
{"conversation_id":"<opaque id>","messages":[{"text":"<opening>"}]}
```

```http
POST /api/eval/conversations/<opaque id>/messages
Content-Type: application/json

{"text":"Please deliver tomorrow morning"}
```

```json
{"messages":[{"text":"<reply>"}]}
```

A silent turn returns an empty messages array. The API never asks the evaluator to pass your operations token. The sandbox contract is at [the TMS root](https://d2fx6o52qv8n2b.cloudfront.net/).

## Runtime settings

| Variable | Purpose |
| --- | --- |
| TMS_API_KEY | Private sandbox poller key. Creating a dedicated tenant keeps this traffic separate from evaluator keys. |
| ENABLE_EVAL | Default 0. Set to 1 for judging. |
| DEMO_MODE | Use 0 on the hosted service. Default 1 locally without a poller key. |
| OPS_TOKEN | Private desk password. Use the generated value. |
| DB_PATH | Writable SQLite path. Docker defaults to /data/relay.db. Mount persistent storage there for durable timelines. |
| HOST and PORT | Local defaults are 127.0.0.1 and 8000. Docker binds 0.0.0.0 and honors the host's PORT. |
| POLL_SECONDS | Default 300 between complete paginated scans. |
| REMINDER_SECONDS | Default 1800 for each inactivity interval. Use 15 for a short local demo only. |
| COHORT_INR | Optional actual spend for the displayed cohort. The desk divides by accepted recovery actions. |

## Pilot limits

Run one process, one replica. Locks, tenant rate budgets and evaluator keys are held in memory. After a restart, the configured poller reconnects. Reopen an evaluator conversation with its key to restore that session. A persistent disk retains state across restarts. The service assumes Python with SQLite JSON support. The sandbox may supply historical attempts. Timeliness on that backlog is not a measure of live outreach speed.

This is a web-chat pilot. Opening a conversation stores the first message in a private channel. A production operator would need an authenticated link-delivery mechanism, identity checks, encrypted storage, retention controls and final courier and payment outcome feeds. The local classifier has limited coverage of unfamiliar phrasing, mixed requests and nonstandard addresses. Replicate production traffic before making accuracy or savings claims.
