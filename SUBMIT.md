# Relay submission checklist

## 1. Run it on your laptop

1. Install Python 3.12 if needed. Extract the ZIP. Keep one untouched copy of the extracted project for GitHub.
2. In your working copy, double-click **start_windows.bat** and let the installation finish. Leave the window open. Open [the local dashboard](http://127.0.0.1:8000).
3. Select an active shipment and click **Open customer chat**. Ask for delivery on the next available morning. Confirm with **Yes**. Check the desk's **Timeline**.
4. Open PowerShell in the project folder. Run the two checks below. The second downloads the official sample pack temporarily in memory. Expect 2,000 openings and 300 outcome checks.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe replay_pilot.py
```

## 2. Create your public repository

- [ ] Use [GitHub's new repository page](https://github.com/new) after the brief unlocks. Choose **Public** and a name such as **relay-ndr-rescue**.
- [ ] Upload the **contents** of the untouched Relay folder. The top level should show README.md, Dockerfile, app.py, requirements.txt and the docs, static and tests folders. Commit the files. Confirm docs/discovery.md is visible.
- [ ] Open the repository in a private browser window and check it is readable. Never upload a ZIP in place of source code. Keep keys, databases, .venv, environment files, the pilot pack and raw transcripts private.

## 3. Connect and deploy

Run this command once on your own laptop in the working folder. It creates your sandbox tenant, prints a new desk password and lists the five settings to copy into your host's private environment settings. Save them privately. Do not record the terminal.

```powershell
.\.venv\Scripts\python.exe setup_pilot.py
```

1. Create a **Web Service** on a Docker-capable host such as [Render](https://dashboard.render.com/). Connect your new GitHub repository and select Docker. Leave the root directory empty when Dockerfile is in the repository root.
2. Enter **TMS_API_KEY**, **OPS_TOKEN**, **ENABLE_EVAL=1**, **DEMO_MODE=0** and **HOST=0.0.0.0**. The first two values must be the secrets from your terminal. Set the health check path to **/health**. Run one instance. The Dockerfile starts the app automatically.
3. For durable state, mount a writable persistent disk at **/data**. Check pricing before choosing a plan. Without persistent storage, a restart or redeploy can lose conversations. A sleeping service can miss reminders and delay evaluator requests.
4. Deploy and open your HTTPS URL. Sign in with OPS_TOKEN. Allow several minutes for the first scan. Check that the live desk shows sandbox shipments. Test login and a new conversation before sharing the URL.

## 4. Verify your public URL

- [ ] Visit your URL with **/health** appended. Expect `{"ok":true,"eval_enabled":true,"demo":false}`.
- [ ] For the live test, run setup_pilot.py a second time to make an independent test tenant. Keep the original deployment settings unchanged. Replace the example URL below with **your own deployment**. At the hidden prompt paste only the second TMS_API_KEY value. The script creates and updates five new sandbox shipments. Allow a few minutes.

```powershell
.\.venv\Scripts\python.exe sandbox_check.py https://YOUR-SERVICE.onrender.com
```

- [ ] Check the resulting timelines for REATTEMPT_SCHEDULED, ADDRESS_UPDATED, PAYMENT_LINK_SENT, RTO_CONFIRMED and CUSTOMER_OPTED_OUT. If the host is waking up, wait for /health before retrying. A 404 on evaluation start can mean an incorrect path, disabled evaluation or a missing open shipment. Check the exact routes in the README.

## 5. Submit and explain

Submit the public GitHub link and the deployed base URL in the requested fields. If the form asks for operator access, share the desk password through a private reviewer channel only. The automated hooks accept the evaluator's own TMS key. Check the full portal for a deadline, recording or disclosure fields outside the screenshot. Review the code and follow your assessment's AI assistance rules.

**Suggested 90-second walkthrough**

- **0–20 seconds** — Explain why calls arrive too late. Show the queue, failure reasons, filters and counts.
- **20–50 seconds** — Correct a bad PIN, show the read-back and confirm. Open the TMS timeline. Explain how reusing one idempotency key prevents duplicate writes.
- **50–70 seconds** — Show a second language and desk takeover. Explain one reminder, escalation and STOP.
- **70–90 seconds** — Report the offline sample checks, the live sandbox checks and the outstanding need for real delivery outcomes. Call the 183 simulated actions recovery attempts. Only a final courier event can confirm a delivery.

[GitHub repository guide](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository) · [Render web services](https://render.com/docs/web-services) · [Render storage](https://render.com/docs/disks)
