# 06 — Troubleshooting and FAQ

> **Previous:** [05 — Versa 4 experience and commands](05-versa4-experience-and-commands.md) · **Next:** [07 — Deployment record](07-deployment-record.md)

Issues 1–7 below are the real problems hit during setup, in the order they usually appear. Each has the symptom, the cause, the fix and a check that it worked. Issue 8 and the FAQ cover other things that break.

Quick checks first:

```bash
# Local
curl -s http://127.0.0.1:8000/

# Cloud (inside the sandbox)
sudo systemctl is-active buddy-alexa
sudo journalctl -u buddy-alexa -n 30 --no-pager
```

---

## 1. `404 NOT_FOUND` on `models/gemini-2.5-flash`

**Symptom:** the bridge logs a Gemini error like:

```text
404 NOT_FOUND ... This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite
```

Alexa says *"Buddy hit an error processing that request."*

**Cause:** the old model name is retired for new users. Something still asks for `gemini-2.5-flash`, usually a config file that wasn't updated.

**Fix:** set the model in `config.toml`, for both your user and root:

```toml
[intelligence]
default_model = "gemini-3.5-flash-lite"
```

If you create `Jarvis(...)` directly in code, pass the model explicitly:

```python
Jarvis(model="gemini-3.5-flash-lite")
```

Then restart the bridge. Locally, stop and restart Uvicorn. In the cloud:

```bash
sudo cp ~/.openjarvis/config.toml /root/.openjarvis/config.toml
sudo systemctl restart buddy-alexa
```

**Verify:**

```bash
grep default_model ~/.openjarvis/config.toml /root/.openjarvis/config.toml
```

**Expected:** both files show `default_model = "gemini-3.5-flash-lite"`. Then run the SDK check from [01 §5](01-prerequisites-and-openjarvis.md#5-verify-the-sdk-end-to-end). It should print an answer, not a 404.

---

## 2. `AQ....` token instead of `AIza...` key

**Symptom:** calls fail with an authentication or "API key not valid" error, or the key looks like it starts with `AQ.`.

**Cause:** the value is an Express- or Vertex-style session token, not a Google AI Studio API key. Those tokens don't work against the standard Gemini endpoints Buddy uses.

**Fix:** create a standard key at <https://aistudio.google.com/app/apikey> that starts with `AIza`, and put it in `.env`:

```text
GEMINI_API_KEY=AIzaYourGoogleAIStudioKeyHere
```

Then reload `.env` (locally with `set -a; source .env; set +a`, in the cloud by copying `.env` and restarting the service).

**Verify:** the key starts with `AIza`, and `gemini_key_loaded` is `true`:

```bash
grep -c '^GEMINI_API_KEY=AIza' .env
curl -s http://127.0.0.1:8000/ | grep -o '"gemini_key_loaded":[a-z]*'
```

**Expected:** `1`, then `"gemini_key_loaded":true`.

---

## 3. "Nothing is listening on this port in the sandbox"

**Symptom:** the InstaBox public URL shows *"Nothing is listening on this port in the sandbox. Start an HTTP server on port 8000."* Or `curl -s http://127.0.0.1:8000/` inside the sandbox returns nothing.

**Causes, in order of likelihood:**

1. The service isn't running (it crashed, or the file was never copied).
2. Uvicorn is bound to the wrong address. `--host 0.0.0.0` listens on all interfaces. `127.0.0.1` listens only on loopback, so InstaBox's published route can't reach it.
3. `jarvis_alexa_bridge.py` is missing from `/data/home/buddy-alexa/`, so the import fails.

**Fix:**

```bash
ls -l /data/home/buddy-alexa/jarvis_alexa_bridge.py
grep ExecStart /etc/systemd/system/buddy-alexa.service
sudo systemctl status buddy-alexa --no-pager
sudo journalctl -u buddy-alexa -n 30 --no-pager
```

Check that `ExecStart` contains `--host 0.0.0.0 --port 8000`. If the file is missing, push it again (see [03 §4](03-instabox-cloud-hosting.md#4-prepare-the-project-folder)). If the unit has the wrong host, edit `/etc/systemd/system/buddy-alexa.service`, then run:

```bash
sudo systemctl daemon-reload
sudo systemctl restart buddy-alexa
```

**Verify:**

```bash
sudo systemctl is-active buddy-alexa
curl -s http://127.0.0.1:8000/
```

**Expected:** `active`, then the health JSON. Then check the public URL from your Mac:

```bash
curl -s https://8000-<your-sandbox-id>.instabox.tech/
```

If the journal shows `ModuleNotFoundError`, the venv is missing a package. Re-run the install in [03 §5](03-instabox-cloud-hosting.md#5-install-the-python-environment).

---

## 4. `systemd` runs as root and can't find `~/.openjarvis/config.toml`

**Symptom:** the service starts but the journal shows a missing-config error, or the SDK falls back to defaults and the model call fails.

**Cause:** `buddy-alexa.service` has no `User=` line, so it runs as **root**. Root's home is `/root`, not `/home/<user>`, so it doesn't read `~/.openjarvis/config.toml`.

**Fix (the one used here):** copy the config to root's home and restart:

```bash
sudo mkdir -p /root/.openjarvis
sudo cp ~/.openjarvis/config.toml /root/.openjarvis/config.toml
sudo chmod 600 /root/.openjarvis/config.toml
sudo systemctl restart buddy-alexa
```

**Alternative (cleaner):** run the service as your own user, so it reads your config directly. Add a line under `[Service]` in the unit file:

```ini
User=<your-username>
```

Then `sudo systemctl daemon-reload && sudo systemctl restart buddy-alexa`. Make sure `/data/home/buddy-alexa` and `.env` are readable by that user.

**Verify:**

```bash
sudo test -f /root/.openjarvis/config.toml && echo "root config present"
sudo systemctl is-active buddy-alexa
```

**Expected:** `root config present`, then `active`.

---

## 5. Alexa ~8-second timeout after InstaBox wakes

**Symptom:** the first *"Open Buddy"* after a quiet period fails, or Alexa says the skill didn't respond. The next request works.

**Cause:** the free InstaBox sandbox pauses after 30 idle minutes. The first request must wake it, and that can take longer than Alexa's ~8-second window. Alexa then gives up, even though the bridge is fine. The bridge's own timeout is 6.5 seconds, so the model call is guarded separately.

**Fix:** pick one of these, as described in [03 §9](03-instabox-cloud-hosting.md#9-auto-suspend-and-keeping-buddy-awake):

- Turn off the idle pause (paid plan): `--auto-suspend 0`.
- Run a daytime keep-alive ping every 20 minutes.
- Say *"Open Buddy"* once to wake the box, then ask your question.

**Verify:** after the box has been idle, request the health endpoint and time it:

```bash
time curl -s -o /dev/null https://8000-<your-sandbox-id>.instabox.tech/
```

**Expected:** a normal response time (well under 8 seconds). If the first call takes longer, the box was paused. Run it again to confirm it's fast once awake.

---

## 6. Forgotten Linux password on the VM

**Symptom:** `sudo` asks for a password you don't remember, or you're locked out of the InstaBox terminal.

**Fix:** use the InstaBox web terminal, which has passwordless `sudo` for the sandbox user. Then reset the password:

```bash
sudo passwd <your-username>
```

If you have SSH access as another account, you can also open a root shell and run `passwd <your-username>`. The earlier notes used `instabox ssh <sandbox-name> --user root`, but `--user` isn't in the `instabox ssh --help` output checked for this guide. Confirm the flag with `instabox ssh --help` before relying on it.

**Verify:**

```bash
sudo -k && sudo -v
```

**Expected:** you're prompted for the new password, and it's accepted.

---

## 7. InstaBox CLI `not_logged_in` error

**Symptom:** `instabox whoami --json` or `instabox create` fails with `not_logged_in`.

**Fix:** sign in, or use an API key:

```bash
instabox login
```

Or, for non-interactive use:

```bash
export INSTABOX_API_KEY="ibk_YOUR_KEY_HERE"
```

Use a placeholder in docs and scripts. Never commit a real `ibk_` key.

**Verify:**

```bash
instabox whoami --json
```

**Expected:** JSON that names your user, with no error.

---

## 8. `.env` values not loaded when running Uvicorn by hand

**Symptom:** locally, `gemini_key_loaded` is `false`, and Gemini replies fail with an error.

**Cause:** `jarvis_alexa_bridge.py` reads environment variables with `os.getenv` and does **not** load `.env` itself. Systemd loads `.env` through `EnvironmentFile=`, but a shell does not.

**Fix:** load `.env` into the shell before starting Uvicorn:

```bash
set -a; source .env; set +a
uvicorn jarvis_alexa_bridge:app --host 0.0.0.0 --port 8000
```

**Verify:**

```bash
curl -s http://127.0.0.1:8000/
```

**Expected:** `"gemini_key_loaded":true`.

---

## Other common problems

### Port 8000 already in use

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
```

Stop the process that's listed, or start Uvicorn on another port (and use that port in the tunnel or publish command).

### `Address already in use` in the cloud

The service is probably already running. Check with `sudo systemctl status buddy-alexa`, and restart it instead of starting a second copy.

### Bridge fails to start with a traceback from `Jarvis()`

The bridge creates `Jarvis()` when the module loads, so a config or key problem stops the whole app. Run the SDK check in [01 §5](01-prerequisites-and-openjarvis.md#5-verify-the-sdk-end-to-end). The error there is the same one the bridge will hit.

### Alexa says "There was a problem with the requested skill's response"

Check the endpoint first (`curl` the `/alexa` URL with a `LaunchRequest`, as in [04 §5](04-alexa-skill-configuration.md#5-configure-the-https-endpoint)). Then check the journal for a traceback. If the bridge is slow, see issue 5.

### Quick tunnel URL stopped working

`cloudflared` quick-tunnel addresses change every run. Copy the new URL from the `cloudflared` output and update the Alexa endpoint ([02 §5](02-local-macos-setup.md#5-expose-https-with-cloudflared)).

### Bridge fails to import on Python 3.11 (fixed)

**Symptom:** starting Uvicorn or the service fails with:

```text
SyntaxError: f-string expression part cannot include a backslash
```

It points at the `Recent context:\n` line in `ask_openjarvis_sync`.

**Cause:** the bridge built the recent-context text with a backslash inside an f-string expression. Only Python 3.12+ accepts that, so 3.11 failed.

**Status:** fixed. The text is now built in its own variable (`context_block`). If you still see this error, your copy of `jarvis_alexa_bridge.py` predates the fix; update it on the machine or in the sandbox (`instabox push`).

**Fix:** copy the fixed bridge file to the machine and restart it. Python 3.11, 3.12 and 3.13 are all supported ([01 §1](01-prerequisites-and-openjarvis.md#1-requirements)).

**Verify:**

```bash
python -c "import jarvis_alexa_bridge" && echo "bridge imports"
```

**Expected:** `bridge imports`. The command loads the bridge and creates `Jarvis()`, so it also surfaces config problems.

### `status` says a different name

`status` and every reply use `ASSISTANT_NAME`. If your shell or service has it set (for example `ASSISTANT_NAME=Ignis`), that name appears instead of `Buddy`. Check with `env | grep ASSISTANT_NAME`.

### `Buddy took too long to think`

The Gemini call went past the 6.5-second guard. Ask a shorter question, or check that the sandbox isn't under-powered. Compare with the timing check in issue 5.

### Model or quota errors (`429`, rate limit)

Check your usage and limits in Google AI Studio. Free-tier quotas are small, so heavy testing can hit them.

### Which Python should I use?

Use **3.11, 3.12 or 3.13**. 3.14 is outside the supported range. Older copies of the bridge fail on 3.11 (see [above](#bridge-fails-to-import-on-python-311-fixed)). See [01 §1](01-prerequisites-and-openjarvis.md#1-requirements).

### Should the service run as root?

It works, but it's not the cleanest choice. The `User=` option in issue 4 runs it as your own account, which removes the need to copy config to `/root`.

---

## Security limitations

Read this before you rely on Buddy for anything sensitive.

- **`/alexa` is only partly authenticated.** Set `ALEXA_SKILL_ID` in `.env`, and the bridge rejects requests from other skills (HTTP 403). It does not yet check Alexa's request signature, so a caller who knows the skill ID and the URL can still send requests. Each one can run a Gemini call, which costs quota.
- **The model may have tools enabled.** If `shell_exec` is in `[tools]`, a request that reaches the model could drive shell commands on the host. Remove it unless you need it.
- **Keys stay out of files.** Real keys belong only in `.env` (`chmod 600`) and `~/.openjarvis/config.toml`. Never write a real `AIza...`, `AQ...` or `ibk_...` value into docs or `.env.example`.

**Mitigations to consider:** restrict `shell_exec`, and add a check on the Alexa request signature in the bridge. Changes to the code are outside these docs.

---

## FAQ

**Can I use Buddy without a watch?** Yes. Any Alexa device signed in to the same account, and the Alexa app's simulator, both work. See [04 §7](04-alexa-skill-configuration.md#7-test-in-the-alexa-simulator).

**Can Buddy push notifications or reminders to my watch?** Not with the current bridge. Its ntfy code has been removed. See [05 §7](05-versa4-experience-and-commands.md#7-wrist-notifications-not-in-the-current-bridge).

**Where is the conversation history stored?** In memory, per session, for the last six turns. It's lost on restart. Say `reset chat` to clear it.

**Can I change the name?** Yes. Change `ASSISTANT_NAME` in `.env` for spoken replies and notification titles, and change the invocation name in the Alexa console ([04 §2](04-alexa-skill-configuration.md#2-set-the-invocation-name-to-buddy)). Both must match what you say.

**Is my data sent to Google?** Each question you ask is sent to Gemini through the SDK to produce a reply, along with recent session history. Read Google's terms for the API you use.

---

**Previous:** [05 — Versa 4 experience and commands](05-versa4-experience-and-commands.md) · **Next:** [07 — Deployment record](07-deployment-record.md)
