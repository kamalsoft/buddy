# Changelog

All notable changes to this project are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `LICENSE`: MIT License.
- `THIRD_PARTY_NOTICES.md`: dependency licenses (`openjarvis`, `fastapi`, `uvicorn`, `google-genai`, `httpx`) with the usage level of each and the obligations that follow.
- `config.toml.example`: OpenJarvis config template with masked values. The Gemini key is read from `GEMINI_API_KEY`, not from this file.
- `docs/07-deployment-record.md`: record of the Alexa skill and InstaBox setup, using placeholders only, with a change log and an explanation of each owner-only field.
- `docs/08-licenses-and-compliance.md`: project license, dependency and service terms, security controls, personal-data table and compliance checklist.
- Documentation suite: `README.md`, `.env.example`, and `docs/01`–`06` (prerequisites, local macOS, InstaBox, Alexa skill, Versa 4 usage, troubleshooting).

### Changed
- `jarvis_alexa_bridge.py`: the recent-context text is built in its own variable instead of inside an f-string, so the bridge imports on Python 3.11, 3.12 and 3.13. The prompt text is unchanged.
- Docs describe the current bridge: the ntfy push, `/notify` endpoint and reminder commands are documented as absent. `NTFY_TOPIC_URL` is marked reserved and unused.
- `.gitignore`: added `.env` and `.venv/`.
- Real endpoints, sandbox IDs and usernames are masked or replaced with placeholders.

### Security
- Open items, not yet fixed: `/alexa` has no authentication and does not verify Alexa request signatures; `shell_exec` is enabled in the example tool list. See `docs/08-licenses-and-compliance.md` §4.
