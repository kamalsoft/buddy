# Buddy (`buddy-alexa`)

**A hands-free voice assistant on your Fitbit Versa 4.** Press the side button, say *"Open Buddy"* or *"Ask Buddy \<question\>"*, and get a short spoken answer from Google Gemini through the OpenJarvis SDK.

It's built from three parts:

- an **Amazon Alexa custom skill** (the voice front end, paired to the watch),
- a **FastAPI bridge** (`jarvis_alexa_bridge.py`) that handles Alexa requests, local voice commands and timeouts,
- the **OpenJarvis Python SDK** calling **`gemini-3.5-flash-lite`** in the cloud.

Buddy runs either on your **MacBook** (for testing, behind a `cloudflared` tunnel) or on an **InstaBox Linux VM** as a `systemd` service with a permanent HTTPS URL.

> **Next:** [01 — Prerequisites and OpenJarvis](docs/01-prerequisites-and-openjarvis.md)

---

## Architecture

```mermaid
flowchart LR
    W["Fitbit Versa 4<br/>side button + mic"] -->|"Open Buddy / Ask Buddy ..."| A["Amazon Alexa Cloud<br/>custom skill: buddy"]
    A -->|"HTTPS POST /alexa"| E["HTTPS endpoint<br/>InstaBox port 8000 or cloudflared"]
    E --> B["FastAPI bridge<br/>jarvis_alexa_bridge.py"]
    B -->|"local commands: no LLM call"| B
    B -->|"asyncio.wait_for, 6.5 s"| J["OpenJarvis SDK<br/>Jarvis().ask()"]
    J -->|"engine = cloud"| G["Google Gemini<br/>gemini-3.5-flash-lite"]
    B -->|"spoken reply"| A
    A -->|"audio + card"| W
```

**Timing:** Alexa gives the skill about 8 seconds to respond. The bridge caps the model call at 6.5 seconds and returns a friendly message if it runs over.

---

## Quick start

From the project folder:

```bash
# 1. Python 3.11, 3.12 or 3.13, virtual environment, packages
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install openjarvis google-genai fastapi uvicorn httpx

# 2. OpenJarvis config (cloud engine, Gemini 3.5 Flash-Lite)
#    Full content and review notes: docs/01-prerequisites-and-openjarvis.md
mkdir -p ~/.openjarvis && $EDITOR ~/.openjarvis/config.toml && chmod 600 ~/.openjarvis/config.toml

# 3. Secrets: copy the template, then put your AIza... key in .env
cp .env.example .env && chmod 600 .env && $EDITOR .env

# 4. Run the bridge locally
set -a; source .env; set +a
uvicorn jarvis_alexa_bridge:app --host 0.0.0.0 --port 8000

# 5. Check it (second terminal)
curl -s http://127.0.0.1:8000/
```

**Expected from step 5** (the `assistant` value is `Buddy` unless `ASSISTANT_NAME` is set differently in your shell):

```json
{"status":"ok","assistant":"Buddy","backend":"openjarvis-sdk","gemini_key_loaded":true}
```

Then follow these in order:

1. [02 — Local macOS setup](docs/02-local-macos-setup.md) to expose HTTPS with `cloudflared`, or
2. [03 — InstaBox cloud hosting](docs/03-instabox-cloud-hosting.md) for an always-on service,
3. [04 — Alexa skill configuration](docs/04-alexa-skill-configuration.md) to create the skill and point it at your endpoint,
4. [05 — Versa 4 experience and commands](docs/05-versa4-experience-and-commands.md) to use it on the watch.

---

## Voice commands

Say these after *"Ask Buddy"*. Local commands run instantly without calling Gemini.

| Say | What it does |
|---|---|
| `reset`, `reset chat`, `reset memory`, `new chat` | Clears conversation memory |
| `repeat`, `say that again` | Repeats the last reply |
| `brief mode`, `short mode` | Short replies (default) |
| `detail mode`, `detailed mode` | Longer spoken replies |
| `status`, `bridge status` | Reports the bridge name and current reply mode |
| `exit`, `goodbye`, `bye` | Ends the session |

Everything else goes to Gemini. Full details and examples are in [05](docs/05-versa4-experience-and-commands.md).

---

## HTTP endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Health check: `status`, `assistant`, `backend`, `gemini_key_loaded` |
| `POST` | `/alexa` | The Alexa skill webhook. Handles `LaunchRequest`, `IntentRequest` and `SessionEndedRequest` |

---

## Repository layout

```text
Jarvis-Alexa/
├── README.md                     ← you are here
├── CLAUDE.md                     ← engineering guide for this repo
├── .env.example                  ← documented environment template (placeholders only)
├── .gitignore                    ← excludes .env and .venv
├── config.toml.example           ← OpenJarvis config template (masked values)
├── LICENSE                       ← MIT License
├── THIRD_PARTY_NOTICES.md        ← dependency licenses and usage levels
├── jarvis_alexa_bridge.py        ← FastAPI bridge
└── docs/
    ├── 01-prerequisites-and-openjarvis.md
    ├── 02-local-macos-setup.md
    ├── 03-instabox-cloud-hosting.md
    ├── 04-alexa-skill-configuration.md
    ├── 05-versa4-experience-and-commands.md
    ├── 06-troubleshooting-and-faq.md
    ├── 07-deployment-record.md
    └── 08-licenses-and-compliance.md
```

---

## Documentation

| # | Guide | Covers |
|---|---|---|
| 01 | [Prerequisites and OpenJarvis](docs/01-prerequisites-and-openjarvis.md) | Python, API key, what OpenJarvis is, install, `config.toml`, SDK check |
| 02 | [Local macOS setup](docs/02-local-macos-setup.md) | Uvicorn on `0.0.0.0:8000`, `cloudflared` HTTPS tunnel |
| 03 | [InstaBox cloud hosting](docs/03-instabox-cloud-hosting.md) | `systemd` service, public HTTPS port, auto-suspend and keep-alive |
| 04 | [Alexa skill configuration](docs/04-alexa-skill-configuration.md) | Skill setup, invocation name `buddy`, interaction model, endpoint, simulator |
| 05 | [Versa 4 experience and commands](docs/05-versa4-experience-and-commands.md) | Watch setup, wake-name journey, spoken commands, reply design |
| 06 | [Troubleshooting and FAQ](docs/06-troubleshooting-and-faq.md) | Eight real setup issues, other problems, security limitations |
| 07 | [Deployment record](docs/07-deployment-record.md) | What is configured in the Alexa console and on InstaBox, with placeholders and a change log |
| 08 | [Licenses and compliance](docs/08-licenses-and-compliance.md) | Project license decision, dependency licenses, service terms, security and data controls |

---

## Security

- Store real keys only in `.env` (`chmod 600`) and `~/.openjarvis/config.toml`. Neither is committed: `.gitignore` excludes `.env`.
- `/alexa` has **no authentication**, and the bridge doesn't verify Alexa request signatures. Read [06 — security limitations](docs/06-troubleshooting-and-faq.md#security-limitations) before exposing the endpoint for anything beyond personal use.
- Review `shell_exec` in the `[tools]` list of `config.toml`.
- The project is released under the **MIT License** ([LICENSE](LICENSE)). Dependency licenses are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), and service terms are in [08 — Licenses and compliance](docs/08-licenses-and-compliance.md).
- Live endpoints, sandbox IDs and keys are never written into this repository. The setup is recorded with placeholders in [07 — Deployment record](docs/07-deployment-record.md).

---

**Next:** [01 — Prerequisites and OpenJarvis](docs/01-prerequisites-and-openjarvis.md)
