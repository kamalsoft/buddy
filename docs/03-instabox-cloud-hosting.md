# 03 — InstaBox cloud hosting

> **Previous:** [02 — Local macOS setup](02-local-macos-setup.md) · **Next:** [04 — Alexa skill configuration](04-alexa-skill-configuration.md)

This is the production topology. Buddy runs as a `systemd` service on an InstaBox Linux VM (sandbox `<sandbox-name>`). Its port 8000 is published over HTTPS by InstaBox, so you don't need `cloudflared` or a laptop that stays awake.

**Why the move:** the MacBook had to stay awake and the tunnel had to run. The VM can keep Buddy available without either.

**Layout on the VM:** everything lives in `/data/home/buddy-alexa`. That keeps `.venv`, `jarvis_alexa_bridge.py` and `.env` across pauses and restarts.

---

## 1. Prerequisites

- An InstaBox account, and the `instabox` CLI on your Mac (`instabox --help` should print usage).
- Finished [01](01-prerequisites-and-openjarvis.md) on your Mac. You'll need your `GEMINI_API_KEY` and the `config.toml` content.

---

## 2. Sign in to the CLI

Interactive (opens a browser with a device code):

```bash
instabox login
```

Or non-interactive, with an API key from your InstaBox dashboard. Replace the placeholder. Never write a real key into a file in this repo:

```bash
export INSTABOX_API_KEY="ibk_YOUR_KEY_HERE"
```

**Verify:**

```bash
instabox whoami --json
```

**Expected:** JSON that names your signed-in user. If you see `not_logged_in`, see [06 — issue 7](06-troubleshooting-and-faq.md#7-instabox-cli-not_logged_in-error).

Check your plan limits:

```bash
instabox usage
```

**Expected:** sandbox and snapshot counts, storage, and limits. Use this to confirm whether `--auto-suspend 0` is available to you (see step 9).

---

## 3. Create the sandbox

```bash
instabox create --name <sandbox-name>
```

- Free plans get a fixed 30-minute idle pause and a 120-minute maximum run per run, growing with use up to 480 minutes.
- **Paid plans** can turn the idle pause off by adding `--auto-suspend 0`. Free plans refuse any value other than 30 minutes.

Paid-plan form:

```bash
instabox create --name <sandbox-name> --auto-suspend 0
```

**Verify:**

```bash
instabox ls
```

**Expected:** a row for `<sandbox-name>` with status `running`.

---

## 4. Prepare the project folder

Create the folder and copy in the bridge file and your `.env`:

```bash
instabox exec <sandbox-name> -- mkdir -p /data/home/buddy-alexa
instabox push <sandbox-name> ./jarvis_alexa_bridge.py /data/home/buddy-alexa/jarvis_alexa_bridge.py
instabox push <sandbox-name> ./.env /data/home/buddy-alexa/.env
```

**Verify the remote paths** (the exact `HOME` layout varies between images):

```bash
instabox exec <sandbox-name> -- ls -la /data/home/buddy-alexa
```

**Expected:** `jarvis_alexa_bridge.py` and `.env` are listed.

Then open a shell and lock down `.env`. Use this interactive shell for the rest of the setup:

```bash
instabox ssh <sandbox-name>
```

Inside the sandbox:

```bash
cd /data/home/buddy-alexa
chmod 600 .env
python3 --version
```

**Expected:** `Python 3.11.x`, `3.12.x` or `3.13.x`. If it's older or missing, install 3.12 (Debian/Ubuntu example, adjust for your image):

```bash
sudo apt-get update && sudo apt-get install -y python3.12 python3.12-venv
```

---

## 5. Install the Python environment

Inside the sandbox, in `/data/home/buddy-alexa`:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install openjarvis google-genai fastapi uvicorn httpx
python -m pip show openjarvis fastapi uvicorn | grep -E '^(Name|Version):'
```

**Expected:** three package name lines and their versions.

---

## 6. Configure OpenJarvis for both users

The `systemd` service runs as **root** (the unit file has no `User=` line). Root reads `/root/.openjarvis/config.toml`, not your home directory. Create the config for your user and for root (inside the sandbox):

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

sudo mkdir -p /root/.openjarvis && sudo cp ~/.openjarvis/config.toml /root/.openjarvis/config.toml
sudo chmod 600 /root/.openjarvis/config.toml
```

> **Review the `[tools]` line.** `shell_exec` gives the model shell access on this VM, and `/alexa` has no authentication. Remove `shell_exec` (and `file_read`) unless you need them. See the warning in [01](01-prerequisites-and-openjarvis.md#4-configure-openjarvis).

**Verify the SDK as root** (this is the identity the service will use):

```bash
sudo bash -c 'set -a; . /data/home/buddy-alexa/.env; set +a; cd /data/home/buddy-alexa; .venv/bin/python -c "from openjarvis import Jarvis; print(Jarvis().ask(\"Reply with exactly the word ready.\"))"'
```

**Expected:** one short line that contains `ready`.

---

## 7. Create the `systemd` service

Still inside the sandbox:

```bash
sudo tee /etc/systemd/system/buddy-alexa.service >/dev/null <<'EOF'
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
EOF
```

Enable and start it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now buddy-alexa
```

### Verify the service

```bash
sudo systemctl is-active buddy-alexa
curl -s http://127.0.0.1:8000/
```

**Expected:**

```text
active
{"status":"ok","assistant":"Buddy","backend":"openjarvis-sdk","gemini_key_loaded":true}
```

If `is-active` says anything other than `active`, or the `curl` is empty:

```bash
sudo journalctl -u buddy-alexa -n 30 --no-pager
```

Then go to [06 — issues 3 and 4](06-troubleshooting-and-faq.md#3-nothing-is-listening-on-this-port-in-the-sandbox).

Leave the SSH session with `exit`.

---

## 8. Publish port 8000 over HTTPS

Install the sandbox-local helper once, from your Mac:

```bash
instabox port setup <sandbox-name>
```

Then publish. From your Mac:

```bash
instabox port publish <sandbox-name> 8000 --name buddy-alexa --public
```

Or from inside the sandbox, after `port setup`:

```bash
instabox-port publish 8000 --name "buddy-alexa"
```

**Expected:** a line with the HTTPS URL, shaped like `https://8000-<your-sandbox-id>.instabox.tech`.

> **Keep it public.** Alexa cannot send the `_token` query parameter that a `--private` link needs, so a private link will break the skill.

Your Alexa endpoint is that URL plus `/alexa`:

```text
https://8000-<your-sandbox-id>.instabox.tech/alexa
```

### Verify the public URL

```bash
instabox port ls <sandbox-name>
curl -s https://8000-<your-sandbox-id>.instabox.tech/
```

**Expected:** `port ls` lists port `8000` with buddy-alexa. `curl` returns the same JSON as step 7.

---

## 9. Auto-suspend and keeping Buddy awake

InstaBox pauses idle sandboxes. Under the default 30-minute idle timer, the box pauses after 30 minutes with no activity. The first request after a pause can take longer than Alexa's ~8-second window, and Alexa then reports a skill error.

Pick one approach:

| Approach | Requirement | Trade-off |
|---|---|---|
| **A. Idle pause off** | Paid plan, `--auto-suspend 0` at create time | Simplest. The box runs continuously, so it uses more compute. |
| **B. Keep-alive ping** | Any plan. A cron job or n8n workflow pings the URL | Free-plan friendly. Pings keep the box up through the daytime window, so it still uses compute. |
| **C. Wake manually** | Any plan | Say *"Open Buddy"* once to wake it, then ask your question. |

### Option B: daytime keep-alive on the Mac (7:00–22:59)

Every 20 minutes, between 7 and 22 local time, `curl` the health endpoint. Open your crontab:

```bash
crontab -e
```

Add this line, with your real public URL:

```text
*/20 7-22 * * * curl -fsS -o /dev/null https://8000-<your-sandbox-id>.instabox.tech/ >/dev/null 2>&1
```

**Verify the crontab and one ping:**

```bash
crontab -l
curl -s -o /dev/null -w '%{http_code}\n' https://8000-<your-sandbox-id>.instabox.tech/
```

**Expected:** the crontab line is listed, and `curl` prints `200`.

**Caveats:**

- A cron job on a sleeping Mac does not run. Keep the Mac awake, or use n8n (an HTTP Request node on a 20-minute schedule, restricted to 07:00–22:59) so the ping runs from a server.
- Each ping counts as activity and resets the idle timer. Overnight the box is allowed to pause, which saves compute.

### Compute quota

Run `instabox usage` to see your remaining compute and limits. Daytime keep-alive uses roughly 16 hours of compute per day. If the free allowance is too small, use option C.

### After a pause or restart

The sandbox files persist, but confirm the service came back:

```bash
instabox exec <sandbox-name> -- sudo systemctl is-active buddy-alexa
instabox port ls <sandbox-name>
```

**Expected:** `active`, and the port 8000 row. If the service is not `active`, start it:

```bash
instabox exec <sandbox-name> -- sudo systemctl start buddy-alexa
```

---

## 10. Update the code later

Push the new file and restart:

```bash
instabox push <sandbox-name> ./jarvis_alexa_bridge.py /data/home/buddy-alexa/jarvis_alexa_bridge.py
instabox exec <sandbox-name> -- sudo systemctl restart buddy-alexa
instabox exec <sandbox-name> -- sudo systemctl is-active buddy-alexa
```

**Expected:** `active`.

---

**Previous:** [02 — Local macOS setup](02-local-macos-setup.md) · **Next:** [04 — Alexa skill configuration](04-alexa-skill-configuration.md)
