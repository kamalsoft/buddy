# 07 — Deployment record (Alexa and InstaBox)

> **Previous:** [06 — Troubleshooting and FAQ](06-troubleshooting-and-faq.md) · **Next:** [08 — Licenses and compliance](08-licenses-and-compliance.md)

This page records how the Buddy skill and its cloud host were configured. It is a record, not a runbook: each step is described once, with the values replaced by placeholders.

**Privacy rule for this record:** do not paste live endpoints, sandbox IDs, public URLs, API keys (`AIza...`, `AQ...`, `ibk_...`), skill IDs, or account identifiers into this file or any other tracked file. Keep the real values in your password manager or a local, git-ignored note, and refer to them here by placeholder.

| Placeholder | Meaning | Where the real value lives |
|---|---|---|
| `<sandbox-name>` | InstaBox sandbox name | InstaBox dashboard / local note |
| `<sandbox-id>` | InstaBox sandbox ID used in the public host name | InstaBox dashboard / local note |
| `<https-endpoint>` | Public HTTPS base URL of port 8000 | Alexa console endpoint field, local note |
| `<skill-id>` | Alexa skill ID | Alexa Developer Console, local note |
| `<gemini-key>` | Google AI Studio key | `.env` only (`chmod 600`) |
| `<owner>` | The person accountable for this deployment | Your name in your own records |

---

## 1. Record status

| Field | Value |
|---|---|
| Record created | 2026-12-12 |
| Deployment owner | `<owner>` |
| Environment | Development (personal use, one Amazon account, one Versa 4) |
| Last reviewed | `<YYYY-MM-DD>` (fill in at each review) |

---

## 2. Alexa skill

| Setting | Configured value | Status |
|---|---|---|
| Skill name | `Buddy` | Set |
| Model type | Custom | Set |
| Hosting | Provision your own (own HTTPS backend) | Set |
| Starting template | Start from scratch | Set |
| Invocation name | `buddy` | Set |
| Interaction model | Full JSON from [04 §3](04-alexa-skill-configuration.md#3-create-the-interaction-model), built successfully | Set |
| Intents | `AskJarvisIntent` (slot `query`, `AMAZON.SearchQuery`), `AMAZON.CancelIntent`, `AMAZON.HelpIntent`, `AMAZON.StopIntent`, `AMAZON.NavigateHomeIntent`, `AMAZON.FallbackIntent` | Set |
| Endpoint type | HTTPS | Set |
| Endpoint URL | `<https-endpoint>/alexa` | Set (value kept out of this file) |
| SSL certificate option | "My development endpoint is a sub-domain of a domain that has a wildcard certificate from a certificate authority" | Set |
| Test enabled for | Development | Set |
| Skill ID | `<skill-id>` | Recorded locally |
| Enabled on the Versa 4's Amazon account | Yes, under Skills & Games → Your Skills → Dev | Owner to confirm |
| Skill certification or publication | Not submitted. Personal development use only. | Set |

**Changes that require updating this record:** any change to the invocation name, the interaction model, the endpoint URL, the certificate option, or the test scope.

---

## 3. InstaBox host

| Setting | Configured value | Status |
|---|---|---|
| CLI | `instabox` installed; signed in with a device-code login or an API key (never stored in this repo) | Set |
| Sandbox name | `<sandbox-name>` | Set |
| Sandbox ID | `<sandbox-id>` | Recorded locally |
| Plan | `<free or paid>` | Owner to confirm (run `instabox usage`) |
| Idle pause (`--auto-suspend`) | `<30m or 0>` | Owner to confirm |
| Project folder | `/data/home/<user>/buddy-alexa` (the `<user>` segment is the sandbox user) | Set |
| Python | 3.11, 3.12 or 3.13 in `.venv` | Owner to confirm |
| Service | `buddy-alexa.service`, `Restart=always`, `EnvironmentFile` pointing at `.env` | Set |
| Service user | root (no `User=` line). `/root/.openjarvis/config.toml` present | Set |
| Port publication | Port `8000`, name `buddy-alexa`, visibility `public` (Alexa cannot send a `_token`, so `--private` breaks the skill) | Set |
| Keep-alive | `<none, cron 7–22 every 20 min, or n8n>` | Owner to decide |
| Config review | `shell_exec` removed from `[tools]` | Owner to decide. See [08 §4](08-licenses-and-compliance.md#4-security-controls-to-accept-or-fix). |

### Checks to repeat at each review

```bash
instabox ls                                            # the sandbox shows as running
instabox port ls <sandbox-name>                        # port 8000 shows buddy-alexa, public
instabox exec <sandbox-name> -- sudo systemctl is-active buddy-alexa   # active
curl -s -o /dev/null -w '%{http_code}\n' <https-endpoint>/   # 200
```

**Expected:** `running`, the port row, `active`, and `200`. The URL is the same one kept in your local note.

---

## 4. Local fallback (not required for production)

The MacBook topology in [02](02-local-macos-setup.md) uses a `cloudflared` quick tunnel. Quick-tunnel addresses change on every run, so this record doesn't store one. If you use it, record only the date and the fact that the endpoint was updated in the Alexa console.

---

## 5. Change log

Add a row for every change to the skill, the host, or the configuration. Don't record the values themselves.

| Date | Change | By |
|---|---|---|
| 2026-12-12 | Initial record: skill created, interaction model built, InstaBox service and port publication set up | `<owner>` |
| `<YYYY-MM-DD>` | `<change>` | `<owner>` |

---

## 6. Owner-only fields: what each one means

These fields depend on your account, your plan, or a decision only you can make. I can't read them from the code or the CLI, so each one below says what to check and what I'd recommend.

### 6.1 Deployment owner (`<owner>`)

- **What it is:** the person accountable for the keys, the endpoint, and the compliance review in [08](08-licenses-and-compliance.md).
- **Why it matters:** someone has to approve changes, rotate keys if they leak, and sign off the checklist.
- **Your input:** enter your name or role in your own records. Don't commit it to the repo if you don't want it public.

### 6.2 Plan (`<free or paid>`)

- **What it is:** your InstaBox subscription tier.
- **Why it matters:** it decides whether the idle pause can be turned off (`--auto-suspend 0`), how long a single run may last (free: 120 minutes, growing to 480; paid: unlimited, per the CLI help), and your compute quota.
- **How to check:** run `instabox usage` and read the plan and limits.
- **Recommendation:** on a free plan, use the daytime keep-alive (option B in [03 §9](03-instabox-cloud-hosting.md#9-auto-suspend-and-keeping-buddy-awake)). On a paid plan, use `--auto-suspend 0` for an always-on service.

### 6.3 Idle pause (`<30m or 0>`)

- **What it is:** how long the sandbox may sit idle before InstaBox pauses it. `30m` is the default. `0` turns the pause off.
- **Why it matters:** after a pause, the first request can take longer than Alexa's ~8-second limit, so the skill reports an error ([06 issue 5](06-troubleshooting-and-faq.md#5-alexa-8-second-timeout-after-instabox-wakes)). `0` avoids that, but it uses more compute.
- **How to check:** The `create` command takes `--auto-suspend` (its help lists the paid and free values). Confirm the value you set on the dashboard, because this page does not show it.
- **Recommendation:** `0` if your plan allows it. Otherwise `30m` with a keep-alive ping.

### 6.4 Python version in `.venv`

- **What it is:** the interpreter the bridge runs under on the VM.
- **Why it matters:** the project supports 3.11, 3.12 and 3.13. Interpreters outside 3.11–3.13 are not supported; 3.14 imports in testing but is outside the supported range.
- **How to check:** `instabox exec <sandbox-name> -- /data/home/<user>/buddy-alexa/.venv/bin/python --version`. The output should be `Python 3.11.x`, `3.12.x` or `3.13.x`.
- **Recommendation:** 3.12 (it is the version the docs use).

### 6.5 Keep-alive (`<none, cron, or n8n>`)

- **What it is:** a scheduled ping to the public health endpoint that keeps the sandbox awake.
- **Why it matters:** it prevents the cold-start delay, but every ping counts as activity, so it uses more compute. A cron job on a sleeping Mac also won't run.
- **Your input:** choose none (accept occasional first-request delays), cron (needs the Mac awake), or n8n (runs from a server).
- **Recommendation:** none on a paid plan with `--auto-suspend 0`. On a free plan, n8n, so the ping doesn't depend on your laptop.

### 6.6 Config review (`shell_exec` removed?)

- **What it is:** whether the model's tool list still includes `shell_exec` and `file_read`.
- **Why it matters:** `/alexa` has no authentication (S1 in [08 §4](08-licenses-and-compliance.md#4-security-controls-to-accept-or-fix)). Anyone who finds the URL can send a request that reaches the model, and with `shell_exec` enabled the model can run shell commands on the host.
- **How to check:** the `[tools]` line in `~/.openjarvis/config.toml` and `/root/.openjarvis/config.toml`. Also compare with `config.toml.example`.
- **Recommendation:** remove `shell_exec`, and `file_read` unless you need it. The bridge only needs text answers.

### 6.7 Skill enabled on the watch's account

- **What it is:** whether the Buddy skill is turned on for the Amazon account paired with your Versa 4.
- **Why it matters:** in Development mode, only devices on that account can reach the skill.
- **How to check:** in the Alexa app, More → Skills & Games → Your Skills → Dev, and confirm Buddy is enabled. Then say *"Open Buddy"* on the watch.

### 6.8 Last reviewed (`<YYYY-MM-DD>`)

- **What it is:** the date you last checked this record against the live setup.
- **Why it matters:** settings drift (plan limits, console changes, term updates), so the date shows how old the check is.
- **Recommendation:** review at least monthly, and after any change in the change log.

### 6.9 Sandbox ID, skill ID and endpoint URL

- **What they are:** identifiers that the Alexa console and InstaBox assign. They are not written here.
- **Where to keep them:** a password manager or a local, git-ignored note. The endpoint URL is also entered into the Alexa console.
- **Why they're masked:** anyone with the endpoint can call the skill, and the skill ID identifies your account (see [08 §5](08-licenses-and-compliance.md#5-personal-data)).

---

**Previous:** [06 — Troubleshooting and FAQ](06-troubleshooting-and-faq.md) · **Next:** [08 — Licenses and compliance](08-licenses-and-compliance.md)
