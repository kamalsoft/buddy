# CLAUDE.md — Buddy (`buddy-alexa`) Repository & Documentation Guide

## 1. Project Overview
- **Project Name:** Buddy (`buddy-alexa`)
- **Purpose:** A hands-free personal voice assistant accessible directly from a **Fitbit Versa 4** smartwatch via a custom **Amazon Alexa Skill**, backed by a **FastAPI** HTTP webhook bridge (`jarvis_alexa_bridge.py`) and the **OpenJarvis Python SDK** (`openjarvis` + Google Gemini `gemini-3.5-flash-lite`).
- **Two Supported Hosting Topologies:**
  1. **Local macOS Box (MacBook Pro):** Runs Uvicorn on `0.0.0.0:8000` and exposes an HTTPS endpoint via a `cloudflared` tunnel (`cloudflared tunnel --url http://localhost:8000`).
  2. **Cloud Linux VM (`instabox.sh` / `###############`):** Runs as a persistent `systemd` service (`buddy-alexa.service`) under `/data/home/buddy-alexa` on port `8000`, exposed over HTTPS via InstaBox port publishing (`instabox-port publish 8000 --name "buddy-alexa"` → `https://8000-########################.instabox.tech/alexa`) without needing `cloudflared`.

---

## 2. End-to-End Architecture & Runtime Behavior
1. **Fitbit Versa 4 → Amazon Alexa Cloud:** Press the physical side button on the Versa 4 and say *"Open Buddy"* (`LaunchRequest`) or *"Ask Buddy <query>"* (`AskJarvisIntent`).
2. **Amazon Alexa Cloud → FastAPI Bridge (`POST /alexa`):** Alexa sends the JSON request payload to the configured HTTPS webhook endpoint (`https://8000-########################.instabox.tech/alexa`). `GET /` provides a JSON health check (`status`, `assistant`, `backend`, `gemini_key_loaded`).
3. **Local Commands & Session State (`jarvis_alexa_bridge.py`):**
   - Instant zero-LLM voice commands: `reset` / `reset chat` / `reset memory` / `new chat`, `repeat` / `say that again`, `brief mode` / `short mode`, `detail mode` / `detailed mode`, `status` / `bridge status`, and `exit` / `goodbye` / `bye`.
   - Per-session state stored in memory: `SESSION_HISTORY` (last 6 turns), `SESSION_LAST_REPLY`, and `SESSION_CONCISE` (defaults to `True` for 1–2 short spoken sentences with no Markdown or bullet points).
4. **Timeout Guard & OpenJarvis SDK (`openjarvis.Jarvis`):**
   - Because Amazon Alexa enforces an ~8-second response timeout, `ask_openjarvis_sync(session_id, prompt)` runs inside `asyncio.wait_for(asyncio.to_thread(...), timeout=6.5)`.
   - Uses `[engine] default = "cloud"` and `[intelligence] default_model = "gemini-3.5-flash-lite"` via Google AI Studio (`GEMINI_API_KEY`).
5. **Optional `ntfy.sh` Push Notifications:**
   - `NTFY_TOPIC_URL` is **optional**. When unset (`""`), `ntfy` is skipped cleanly with zero impact on Versa 4 voice Q&A. When set, supports pushing notes/reminders to the phone and watch.

---

## 3. Complete Chronological Journey & Versa 4 Setup Experience
When authoring `README.md` and `docs/`, preserve all of these real-world decisions and experiences:

1. **Initial Local MacBook Prototype ("Open Jarvis"):**
   - Built `jarvis_alexa_bridge.py` on macOS using a Python virtual environment, Uvicorn on port `8000`, `cloudflared` for HTTPS exposure, and an Alexa skill with `AskJarvisIntent` and a `{query}` slot (`AMAZON.SearchQuery`).
   - Confirmed `ntfy` is not required for local or cloud voice Q&A.
2. **Wake / Invocation Name Journey on Fitbit Versa 4:**
   - Started with `"Open Jarvis"`, then tried `"Hello Buddy"` (4 syllables—too long to speak quickly into a watch microphone).
   - Explored short modern/vibe names (`Koda`, `Vex`, `Atlas`, `Axon`, `Zeno`, `Nyx`, `Kai`, `Sol`), Tamil & Tamil-nature names (`Kavi`, `Nila`, `Oli`, `Arivu`, `Kurinji`, `Thendral`, `Mugil`, `Kadir`, `Thunai`, `Maram`), and Latin names (`Lux`, `Solis`, `Aura`, `Silva`, `Comes`, `Vita`, `Ignis`).
   - Tested `"Ignis"`, found pronunciation/recognition on the watch awkward, and chose **`"buddy"`** (`ASSISTANT_NAME="Buddy"`): two crisp, natural syllables (`Bud-dy`) that both you and the Versa 4 microphone catch immediately.
   - Single-word invocation names (`buddy`) work in Alexa **Development** mode for personal use; 2+ words are only needed if publishing a public skill.
3. **Migration to `instabox.sh` Linux VM (`###############`):**
   - Moved from MacBook to InstaBox (`###############`) so Buddy runs in the cloud without keeping the laptop awake or running `cloudflared`.
   - Stored project files under `/data/home/buddy-alexa` so `.venv`, `jarvis_alexa_bridge.py`, and `.env` persist across VM pauses/restarts.
   - Configured `/etc/systemd/system/buddy-alexa.service` and published port `8000` via `instabox-port publish 8000 --name "buddy-alexa"`.
4. **InstaBox Sleep, Keep-Alive & Compute Quota Behavior:**
   - Free-tier InstaBox boxes default to `--auto-suspend 30m` (auto-pausing after 30 idle minutes) and cap continuous runs at **120–480 minutes** before a cooldown.
   - Inbound requests to a published port do not always wake a paused box fast enough before Alexa's ~8-second timeout—requiring either `--auto-suspend 0` (when supported by the plan after `instabox login` or `INSTABOX_API_KEY=ibk_...`), repeating *"Open Buddy"* once awake, or running a daytime-only (`7-22`) keep-alive ping every 20 minutes via macOS `crontab` or `n8n` (conserving free monthly compute hours overnight).

---

## 4. Real Troubleshooting Incidents & Exact Fixes
Document all 6 issues encountered during setup in `docs/06-troubleshooting-and-faq.md` (and summarize key ones in setup guides):

1. **`404 NOT_FOUND` on `models/gemini-2.5-flash`:**
   - *Symptom:* Gemini API returns `This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite`.
   - *Fix:* Set `default_model = "gemini-3.5-flash-lite"` in `config.toml` and pass `model="gemini-3.5-flash-lite"` if initializing `Jarvis(...)` directly.
2. **`AQ....` Token vs. `AIza...` Google AI Studio Key:**
   - *Symptom:* Express/Vertex session tokens starting with `AQ....` fail against standard Gemini AI Studio endpoints.
   - *Fix:* Use a standard Google AI Studio API key starting with `AIza...` in `.env` (`GEMINI_API_KEY`).
3. **"Nothing is listening on this port in the sandbox. Start an HTTP server on port 8000."**
   - *Symptom:* InstaBox public URL shows no listener on port `8000`, or `curl -s http://127.0.0.1:8000/` returns empty.
   - *Fix:* Ensure `jarvis_alexa_bridge.py` exists in `/data/home/buddy-alexa/`, Uvicorn binds `--host 0.0.0.0 --port 8000`, and inspect `sudo systemctl status buddy-alexa` + `sudo journalctl -u buddy-alexa -n 30 --no-pager`.
4. **`systemd` Running as `root` Missing `~/.openjarvis/config.toml`:**
   - *Symptom:* `buddy-alexa.service` runs as `root` and misses user-level `~/.openjarvis/config.toml` under `/home/###########/.openjarvis/config.toml`.
   - *Fix:* Copy the config to `/root/.openjarvis/config.toml` (`sudo mkdir -p /root/.openjarvis && sudo cp ~/.openjarvis/config.toml /root/.openjarvis/config.toml`) and run `sudo systemctl restart buddy-alexa`.
5. **Forgotten Linux VM User Password on InstaBox:**
   - *Fix:* Connect as `root` via `instabox ssh ############### --user root` (or open the InstaBox web terminal with passwordless `sudo`) and run `passwd ###########` (or `sudo passwd ###########`).
6. **InstaBox CLI `not_logged_in` Error:**
   - *Fix:* Run `instabox login` or export `INSTABOX_API_KEY="ibk_..."` before calling `instabox whoami --json` or `instabox update`.

---

## 5. Standard Configurations & Snippets

### OpenJarvis Config (`~/.openjarvis/config.toml` & `/root/.openjarvis/config.toml`)
```toml
[engine]
default = "cloud"

[intelligence]
default_model = "gemini-3.5-flash-lite"

[agent]
default_agent = "simple"

[tools]
enabled = ["code_interpreter", "web_search", "file_read", "shell_exec"]```

## Environment File (/data/home/buddy-alexa/.env)
GEMINI_API_KEY=AIzaYourGoogleAIStudioKeyHere
ASSISTANT_NAME=Buddy
# Optional:
# NTFY_TOPIC_URL=[https://ntfy.sh/your-topic](https://ntfy.sh/your-topic)

Systemd Unit (/etc/systemd/system/buddy-alexa.service)
[Unit]
Description=Buddy OpenJarvis Alexa Bridge
After=network.target

[Service]
Type=simple
WorkingDirectory=/data/home/buddy-alexa
EnvironmentFile=/data/home/buddy-alexa/.env
ExecStart=/data/home/buddy-alexa/.venv/bin/uvicorn jarvis_alexa_bridge:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target

Alexa Skill Interaction Model JSON
{
    "interactionModel": {
        "languageModel": {
            "invocationName": "buddy",
            "intents": [
                {
                    "name": "AskJarvisIntent",
                    "slots": [
                        {
                            "name": "query",
                            "type": "AMAZON.SearchQuery"
                        }
                    ],
                    "samples": [
                        "ask {query}",
                        "tell me {query}",
                        "check {query}",
                        "give me {query}",
                        "what is {query}",
                        "what are {query}",
                        "whats {query}",
                        "how do i {query}",
                        "how to {query}",
                        "how can i {query}",
                        "why is {query}",
                        "why do {query}",
                        "can you {query}",
                        "could you {query}",
                        "please {query}",
                        "explain {query}",
                        "summarize {query}",
                        "find {query}",
                        "search for {query}",
                        "help me {query}",
                        "write {query}",
                        "create {query}",
                        "calculate {query}",
                        "status {query}",
                        "reset {query}",
                        "repeat {query}",
                        "brief {query}",
                        "detail {query}"
                    ]
                },
                {
                    "name": "AMAZON.CancelIntent",
                    "samples": []
                },
                {
                    "name": "AMAZON.HelpIntent",
                    "samples": []
                },
                {
                    "name": "AMAZON.StopIntent",
                    "samples": []
                },
                {
                    "name": "AMAZON.NavigateHomeIntent",
                    "samples": []
                },
                {
                    "name": "AMAZON.FallbackIntent",
                    "samples": []
                }
            ],
            "types": []
        }
    }
}


6. Target Repository Documentation Layout & Rules
Create and maintain this documentation structure:

├── README.md
├── CLAUDE.md
├── .env.example
└── docs/
    ├── 01-prerequisites-and-openjarvis.md
    ├── 02-local-macos-setup.md
    ├── 03-instabox-cloud-hosting.md
    ├── 04-alexa-skill-configuration.md
    ├── 05-versa4-experience-and-commands.md
    └── 06-troubleshooting-and-faq.md


Security: Never write real AIza..., AQ...., or ibk_... secrets into documentation or .env.example; always use placeholders and chmod 600 .env.

Completeness: Include exact commands, Verification: checks with expected outputs, and Previous / Next navigation links across README.md and docs/.