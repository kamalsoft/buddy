# 02 — Local macOS setup

> **Previous:** [01 — Prerequisites and OpenJarvis](01-prerequisites-and-openjarvis.md) · **Next:** [03 — InstaBox cloud hosting](03-instabox-cloud-hosting.md)

This is the first topology that was built: Buddy runs on your MacBook under Uvicorn, and a `cloudflared` quick tunnel gives Alexa a public HTTPS address. Use it for testing. The laptop must stay awake and online for Buddy to work. For always-on use, see [03](03-instabox-cloud-hosting.md).

---

## 1. Prerequisites

- Finished [01](01-prerequisites-and-openjarvis.md): venv created, packages installed, `~/.openjarvis/config.toml` written.
- Install `cloudflared` with Homebrew, if you don't have it:

```bash
brew install cloudflared
cloudflared --version
```

**Expected:** a line such as `cloudflared version 2026.x.x`.

---

## 2. Create `.env`

```bash
cd ~/code/Jarvis-Alexa
cp .env.example .env
chmod 600 .env
nano .env
```

Set `GEMINI_API_KEY` to your `AIza...` key. Leave `ASSISTANT_NAME=Buddy`. Leave `NTFY_TOPIC_URL` commented out: the current bridge doesn't use it (see [05 §7](05-versa4-experience-and-commands.md#7-wrist-notifications-not-in-the-current-bridge)).

Check the mode:

```bash
ls -l .env
```

**Expected:** `-rw-------`.

---

## 3. Start the bridge on `0.0.0.0:8000`

Open a terminal and keep it open while you test:

```bash
cd ~/code/Jarvis-Alexa
source .venv/bin/activate
set -a; source .env; set +a
uvicorn jarvis_alexa_bridge:app --host 0.0.0.0 --port 8000
```

**Expected output (last lines):**

```text
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

`--host 0.0.0.0` makes the server reachable from other devices on your Wi-Fi, not just from your Mac. The spec for this setup calls for `0.0.0.0`. Don't use `127.0.0.1` here: `cloudflared` then may not reach the server, which is the "nothing is listening" problem in [06](06-troubleshooting-and-faq.md#3-nothing-is-listening-on-this-port-in-the-sandbox).

---

## 4. Verify locally

Open a **second** terminal for these checks.

### 4a. Health check

```bash
curl -s http://127.0.0.1:8000/
```

**Expected:**

```json
{"status":"ok","assistant":"Buddy","backend":"openjarvis-sdk","gemini_key_loaded":true}
```

`gemini_key_loaded` must be `true`. If it is `false`, `.env` was not loaded into this shell. Re-run `set -a; source .env; set +a` in the server terminal and restart Uvicorn.

### 4b. Local command (no LLM call)

This simulates what Alexa sends for "Ask Buddy status":

```bash
curl -s -X POST http://127.0.0.1:8000/alexa \
  -H 'Content-Type: application/json' \
  -d '{"version":"1.0","session":{"sessionId":"local-test-1"},"request":{"type":"IntentRequest","intent":{"name":"AskJarvisIntent","slots":{"query":{"name":"query","value":"status"}}}}}'
```

**Expected** (the `outputSpeech.text` field):

```text
"text":"Buddy bridge online in brief mode."
```

If your shell has `ASSISTANT_NAME` set to something else, the name in this and other replies changes with it.

### 4c. Full LLM round trip

```bash
curl -s -X POST http://127.0.0.1:8000/alexa \
  -H 'Content-Type: application/json' \
  -d '{"version":"1.0","session":{"sessionId":"local-test-2"},"request":{"type":"IntentRequest","intent":{"name":"AskJarvisIntent","slots":{"query":{"name":"query","value":"what is the capital of France"}}}}}'
```

**Expected:** `outputSpeech.text` is a one- or two-sentence answer that mentions Paris. It usually arrives within a few seconds. If it says `Buddy took too long to think`, the Gemini call exceeded the 6.5-second guard. Try again. If it says `Buddy hit an error`, check the server terminal for the traceback.

---

## 5. Expose HTTPS with `cloudflared`

In a **third** terminal:

```bash
cloudflared tunnel --url http://localhost:8000
```

**Expected:** near the top of the output, a line like:

```text
https://<random-words>.trycloudflare.com
```

Copy that URL. Then verify it from your laptop:

```bash
curl -s https://<random-words>.trycloudflare.com/
```

**Expected:** the same JSON as step 4a.

### Your Alexa endpoint

Your endpoint is the tunnel URL with `/alexa` appended:

```text
https://<random-words>.trycloudflare.com/alexa
```

Enter this in the Alexa Developer Console as described in [04](04-alexa-skill-configuration.md#5-configure-the-https-endpoint).

> **Quick tunnels change address.** Every time you restart `cloudflared`, you get a new `trycloudflare.com` address. You must update the Alexa endpoint each time. A named Cloudflare tunnel gives a stable address, but it needs a domain you control, so it's outside this guide.

---

## 6. Keep the Mac awake (optional)

If the laptop sleeps, the tunnel and bridge stop. To prevent idle sleep while Buddy runs, keep this running in a fourth terminal:

```bash
caffeinate -i
```

Stop it with `Ctrl+C`.

---

## 7. Stop everything

Press `Ctrl+C` in the Uvicorn terminal and in the `cloudflared` terminal.

**Verify nothing is listening:**

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
```

**Expected:** no output.

---

**Previous:** [01 — Prerequisites and OpenJarvis](01-prerequisites-and-openjarvis.md) · **Next:** [03 — InstaBox cloud hosting](03-instabox-cloud-hosting.md)
