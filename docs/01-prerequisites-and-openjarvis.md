# 01 — Prerequisites and OpenJarvis

> **Previous:** [README](../README.md) · **Next:** [02 — Local macOS setup](02-local-macos-setup.md)

This guide covers everything Buddy needs before you run it on either a Mac or a cloud VM.

---

## 1. Requirements

| Requirement | Details |
|---|---|
| Python | **3.11, 3.12 or 3.13.** Use 3.12 if unsure. See the note below. |
| OS | macOS (local) or Linux (InstaBox VM) |
| Google AI Studio API key | Starts with `AIza`. Create one at <https://aistudio.google.com/app/apikey> |
| Amazon Developer account | Needed for the Alexa Developer Console (see [04](04-alexa-skill-configuration.md)) |
| Fitbit Versa 4 | Paired to a phone with the Fitbit app and signed in to Alexa |
| `cloudflared` | Local macOS only (see [02](02-local-macos-setup.md)) |
| InstaBox account | Cloud hosting only (see [03](03-instabox-cloud-hosting.md)) |

> **Python version note.** `openjarvis` declares `Requires-Python >=3.10`. This project supports **3.11, 3.12 and 3.13**. An earlier bridge build failed on 3.11 (an f-string backslash, now fixed); see [06](06-troubleshooting-and-faq.md#bridge-fails-to-import-on-python-311-fixed). 3.14 imports cleanly in testing but is outside the supported range.

### Key types

- **Use an `AIza...` key.** Standard Google AI Studio keys start with `AIza`. Session or token strings that start with `AQ.` do not work against the Gemini endpoints Buddy uses. See [06](06-troubleshooting-and-faq.md#2-aq-token-instead-of-aiza-key).
- **Never paste keys into docs, code or chat logs.** Store them only in `.env`, which must be `chmod 600`.

---

## 2. What OpenJarvis is

OpenJarvis is an open-source, modular AI assistant backend published on PyPI as `openjarvis`. It provides:

- **A Python SDK**: `from openjarvis import Jarvis`. Buddy calls `Jarvis().ask(prompt)` and gets back a string.
- **A `jarvis` command-line tool**: `jarvis --help`, installed by the same package (`openjarvis.cli:main`).
- **Configuration** read from `~/.openjarvis/config.toml`. Buddy sets the engine to `cloud` and the model to `gemini-3.5-flash-lite`.

Buddy uses only the SDK's `ask` call. The bridge adds the voice-specific logic (short replies, session memory, local commands and timeouts). The model itself runs in Google's cloud, so the box running Buddy needs no GPU.

---

## 3. Install

Run these from the project folder (`Jarvis-Alexa/`):

```bash
python3.12 --version                     # must print Python 3.11.x, 3.12.x or 3.13.x
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install openjarvis google-genai fastapi uvicorn httpx
```

On macOS with Homebrew, `python3.12` is `brew install python@3.12` and then `/opt/homebrew/bin/python3.12`. On a Linux VM, see the Python step in [03](03-instabox-cloud-hosting.md#4-prepare-the-project-folder).

**Expected:** the last `pip` command ends with `Successfully installed ...` and includes `openjarvis`, `google-genai`, `fastapi`, `uvicorn` and `httpx`.

### Verify the install

```bash
python -m pip show openjarvis google-genai fastapi uvicorn httpx | grep -E '^(Name|Version):'
jarvis --help
```

**Expected:**

- Five `Name:` lines and five `Version:` lines, one per package. `openjarvis` was `1.0.2` when this was written. Newer versions should also work.
- `jarvis --help` prints a usage message and exits with status 0. Check with `echo $?`.

---

## 4. Configure OpenJarvis

Create `~/.openjarvis/config.toml` with exactly this content (the same template is in the repo as `config.toml.example`, with masked values):

```bash
mkdir -p ~/.openjarvis
cat > ~/.openjarvis/config.toml <<'EOF'
[engine]
default = "cloud"

[intelligence]
default_model = "gemini-3.5-flash-lite"

[agent]
default_agent = "simple"

[tools]
enabled = ["code_interpreter", "web_search", "file_read", "shell_exec"]
EOF
chmod 600 ~/.openjarvis/config.toml
```

> **Security warning — review the `[tools]` line before going live.** `shell_exec` lets the model run shell commands on the host. The `/alexa` endpoint has no authentication (see [06](06-troubleshooting-and-faq.md#security-limitations)), so anyone who learns your public URL could reach the tools. For a safer setup, remove `shell_exec` (and `file_read`) from the list. The bridge only needs the model to answer questions.

### Why these values matter

| Key | Value | Effect |
|---|---|---|
| `engine.default` | `"cloud"` | Calls Google's hosted Gemini API. No local model download. |
| `intelligence.default_model` | `"gemini-3.5-flash-lite"` | Current model name. The older `gemini-2.5-flash` returns a 404 (see [06](06-troubleshooting-and-faq.md#1-404-not_found-on-modelsgemini-25-flash)). |
| `agent.default_agent` | `"simple"` | Single-turn agent, which suits short voice replies. |

### Make the key visible to the SDK

Buddy's code reads `GEMINI_API_KEY` from the environment. Create `.env` in the project folder from the template, then lock it down:

```bash
cp .env.example .env
chmod 600 .env
nano .env        # set GEMINI_API_KEY to your real AIza... key
```

Load it into the current shell before running any Python that uses the SDK. The bridge does **not** read `.env` by itself:

```bash
set -a; source .env; set +a
```

---

## 5. Verify the SDK end to end

Run this from the project folder, with `.env` loaded and the venv active:

```bash
set -a; source .env; set +a
python -c "from openjarvis import Jarvis; print(Jarvis().ask('Reply with exactly the word ready.'))"
```

**Expected:** one short line that contains `ready`. The exact wording varies.

**If it fails:**

| Error mentions | Go to |
|---|---|
| `404` / `no longer available to new users` | [06 — issue 1](06-troubleshooting-and-faq.md#1-404-not_found-on-modelsgemini-25-flash) |
| `API key not valid` / `401` / `403` | [06 — issue 2](06-troubleshooting-and-faq.md#2-aq-token-instead-of-aiza-key) |
| `ModuleNotFoundError` | Re-run the install step and make sure the venv is active |

Also confirm the file permissions:

```bash
ls -l ~/.openjarvis/config.toml .env
```

**Expected:** both lines start with `-rw-------`.

---

**Previous:** [README](../README.md) · **Next:** [02 — Local macOS setup](02-local-macos-setup.md)
