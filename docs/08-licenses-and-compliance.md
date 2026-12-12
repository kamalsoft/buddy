# 08 — Licenses and compliance

> **Previous:** [07 — Deployment record](07-deployment-record.md) · **Next:** [README](../README.md)

This page covers three things: the license of this project, the licenses of the code it depends on, and the terms of each third-party service it uses. It also lists the compliance controls and the decisions still open. It is documentation, not legal advice. Have the owner or counsel review it before you rely on it.

---

## 1. Project license

**Status: decided — MIT License.** The full text is in [`LICENSE`](../LICENSE) at the repository root. The license covers the project's own code and documentation only. Dependencies keep their own licenses (§2).

| Item | Value | Notes |
|---|---|---|
| License | MIT | Permissive. Others may use, copy, modify, merge, publish, distribute, sublicense and sell the code, provided the copyright and permission notice are kept. No warranty. |
| Copyright line | `Copyright (c) 2026 The buddy-alexa authors` | A neutral holder name. Replace it with your legal name if you want your name on it; then update `LICENSE`. |

Because the MIT text requires the notice to stay with copies of the code, keep `LICENSE` in any copy or fork you share.

---

## 2. Dependencies and their licenses

These were read from the package metadata of the versions current when this page was written. Transitive dependencies (the packages those depend on) were not audited here. Re-run the check in §2.1 before any redistribution.

The usage level sets what obligations apply. The full table, with license text locations, is in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

| Package | Usage level | Version checked | License | Obligation when the project is shared |
|---|---|---|---|---|
| `openjarvis` | A. Imported by the bridge (`from openjarvis import Jarvis`) | 1.0.2 | Apache-2.0 | Keep its license text. Include any NOTICE file (none in the checked wheel). Mark modified files if you change it. |
| `fastapi` | A. Imported by the bridge | 0.168.0 | MIT | Keep the MIT notice. |
| `uvicorn` | B. Launched as the server process, not imported | 0.56.0 | BSD-3-Clause | Keep the copyright notice and disclaimer. |
| `google-genai` | C. Installed for the SDK's cloud engine, not imported by the bridge | 3.9.0 | Apache-2.0 | As for `openjarvis`. |
| `httpx` | C. Installed, not imported by the bridge | 0.29.0 | BSD-3-Clause | Keep the copyright notice and disclaimer. |
| Python | D. Runtime interpreter | 3.11, 3.12 or 3.13 | Python Software Foundation License | Governed by the Python distribution you use. |

**What this means in practice.** Nothing from these packages is copied into this repository, so the project's MIT license doesn't cover them. Their own terms apply to the installed copies. Obligations arise when you redistribute an environment that includes them (a Docker image, a zipped `.venv`, or a sandbox snapshot). In that case, include their license texts. Apache-2.0 requires a copy of the license and any NOTICE file, and BSD-3 and MIT require their notices to be kept.

### 2.1 Check the full dependency tree

Run this inside the project venv to list every installed package and its license:

```bash
source .venv/bin/activate
python -m pip install pip-licenses
pip-licenses --from=mixed --format=markdown
```

**Expected:** a table with one row per installed package (including transitive ones) and its license. Look for any license not on the list above, such as GPL or AGPL, and raise it with the owner before shipping.

---

## 3. Third-party services and their terms

Each service has its own terms. Read the current version on the provider's site before you rely on it, because these change. The links below are the starting points.

| Service | Role in Buddy | Terms to read | What it means for this project |
|---|---|---|---|
| Amazon Alexa (Developer Console and Alexa Skills Kit) | Voice front end, skill hosting configuration | Amazon Developer Services Agreement and Alexa Skill policies: <https://developer.amazon.com/en-US/alexa/console/ask> | Personal development skill only. Publishing a skill publicly requires certification and must meet Amazon's policies. Voice data is handled by Amazon under its own privacy terms. |
| Google AI Studio and the Gemini API | Model that answers questions | Google AI Studio and Gemini API terms: <https://ai.google.dev/gemini-api/terms> | Each question is sent to Google. Free-tier data handling can differ from paid tiers, so check the current terms before sending sensitive content. |
| InstaBox | Cloud Linux VM and public HTTPS port publishing | InstaBox terms and acceptable-use policy on the InstaBox site | Check that publishing a public endpoint and running a service are allowed on your plan, and check any limits on idle use and keep-alive pings. |
| Cloudflare (`cloudflared` quick tunnel) | Local HTTPS tunnel in [02](02-local-macos-setup.md) | Cloudflare terms and its Quick Tunnel documentation | Quick tunnels are intended for testing. Don't use one for a production endpoint. |
| Fitbit and Alexa on the Versa 4 | Watch hardware and app | Fitbit terms of service and Amazon device terms | Governs the watch and app, not Buddy's code. |

---

## 4. Security controls (to accept or fix)

These are gaps in the current deployment, with the status the owner needs to decide.

| # | Control | Current state | Required action | Owner decision |
|---|---|---|---|---|
| S1 | Alexa request verification | Partly done. Set `ALEXA_SKILL_ID` to reject requests from other skills (HTTP 403). Malformed requests return 400. Certificate and signature checks are not implemented. | Set `ALEXA_SKILL_ID` in `.env`. Add signature verification as a separate, reviewed change, or accept the risk in writing. | `<pending>` |
| S2 | Access to model tools | `[tools]` includes `shell_exec` and `file_read` | Remove `shell_exec` (and `file_read` if not needed) from `config.toml`, on both the user and root copies | `<pending>` |
| S3 | Secrets at rest | `.env` and `config.toml` are `chmod 600`. `.env` is git-ignored. | Keep. Re-check permissions after each copy. | Accepted |
| S4 | Secrets in documentation | No live keys, endpoints or sandbox IDs are in the docs. Placeholders are used. | Keep. Scan before each commit. | Accepted |
| S5 | Key rotation | Not scheduled | Rotate the Gemini key if it was ever pasted into a shared place, a log, or a chat. | `<pending>` |
| S6 | Logging of personal content | The bridge logs each query at INFO level (`AskJarvisIntent received query=...`) | Decide a retention period for journal logs, or reduce the logging | `<pending>` |
| S7 | Public endpoint exposure | Port 8000 is public, as Alexa requires | Limit exposure to the skill's use. Consider the signature check in S1 first. | `<pending>` |
| S8 | Development-only skill | Yes, personal use only | Keep the skill in Development. Don't publish without a certification review. | Accepted |

---

## 5. Personal data

| Data | Where it goes | How long it is kept | Notes |
|---|---|---|---|
| Spoken requests | Alexa cloud (Amazon), then Buddy's bridge, then Google Gemini | Under each provider's terms. The bridge keeps no database. | Don't use Buddy for sensitive personal data unless you accept those terms. |
| Session history (last six entries per session) | Bridge memory | Until `reset chat` or a restart | Cleared on restart. |
| Request logs | Bridge logs (journal on the VM, terminal locally) | Until rotated or deleted (see S6) | Contains the query text. |
| Keys and endpoints | `.env`, `config.toml`, Alexa console, InstaBox | Until rotated or removed | Never in tracked files. |

Only the owner uses this deployment, so there are no other data subjects. If you let others use the skill, review this table with them in mind and, where the law requires it, get their consent.

---

## 6. Compliance checklist

Run through this at each review. Record the result in [07](07-deployment-record.md#5-change-log).

- [x] Project license decided (MIT) and `LICENSE` file added (§1). Copyright line confirmed by owner: `<pending>`
- [ ] `THIRD_PARTY_NOTICES.md` matches the installed packages and usage levels (§2)
- [ ] Dependency license scan run and reviewed (§2.1)
- [ ] Service terms re-read; no new restriction affects personal use (§3)
- [ ] Security decisions S1, S2, S5, S6, S7 recorded (§4)
- [ ] `.env` and `~/.openjarvis/config.toml` are `chmod 600`, and not in version control
- [ ] No live endpoints, IDs or keys in tracked files (`grep` for `AIza`, `AQ.`, `ibk_`, and the public host name)
- [ ] Deployment record matches the live setup (§07)

---

**Previous:** [07 — Deployment record](07-deployment-record.md) · **Next:** [README](../README.md)
