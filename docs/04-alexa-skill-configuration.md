# 04 — Alexa skill configuration

> **Previous:** [03 — InstaBox cloud hosting](03-instabox-cloud-hosting.md) · **Next:** [05 — Versa 4 experience and commands](05-versa4-experience-and-commands.md)

This guide sets up the custom Alexa Skill that receives your voice requests from the Fitbit Versa 4 and forwards them to Buddy's `/alexa` endpoint. Amazon's console labels change now and then. If a button name doesn't match, look for the same control nearby.

You need an HTTPS endpoint from [02](02-local-macos-setup.md) (local) or [03](03-instabox-cloud-hosting.md) (cloud) before you start step 5.

---

## 1. Create the skill

1. Go to the [Alexa Developer Console](https://developer.amazon.com/alexa/console/ask) and sign in with the Amazon account that's paired with your Versa 4.
2. Click **Create Skill**.
3. **Skill name:** `Buddy`
4. **Primary locale:** English (US) (or your locale; match the language you'll speak)
5. **Choose a model:** **Custom**
6. **Choose a method to host your skill's backend resources:** **Provision your own**
7. Click **Create Skill**, then choose the **Start from Scratch** template.

**Verify:** the skill's dashboard opens with a left-hand menu that contains **Build**, **Code**, **Test**, **Distribution** and **Configuration**. (Newer consoles may show *Endpoint* as a separate item under Build.)

---

## 2. Set the invocation name to `buddy`

1. Go to **Build → Invocations → Skill Invocation Name**.
2. Enter `buddy`.

### Single-word rules

- **Development mode (personal use):** a one-word invocation name like `buddy` works on your own devices. This is how Buddy runs. Say *"Ask Buddy what is ..."* or *"Open Buddy"*.
- **Public skill:** if you publish the skill to other users, Amazon's certification rules generally require a multi-word invocation name (for example, "buddy assistant"). Plan to change the name before publishing. You don't need to for personal use.

> **Why `buddy`?** It was chosen after testing several alternatives on the watch microphone. See [05 — the wake-name journey](05-versa4-experience-and-commands.md#2-the-wake-name-journey).

---

## 3. Create the interaction model

1. Go to **Build → JSON Editor** (some consoles show this under *Interaction Model → JSON Editor*).
2. Replace the editor contents with the JSON below.
3. Click **Save Model**, then **Build Model**.

```json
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
```

**Verify:** the console shows **Build Successful** (or *Model built*) with no errors. If it reports an error, the usual cause is a pasted JSON fragment. Make sure you pasted the whole object.

### What each part does

| Element | Purpose |
|---|---|
| `invocationName: "buddy"` | The word you say after "Alexa" (or on its own with "Open"). |
| `AskJarvisIntent` | The main intent. `{query}` captures everything after the trigger phrase. |
| `AMAZON.SearchQuery` | A slot type that captures free-form phrases. |
| `AMAZON.StopIntent`, `CancelIntent`, `NavigateHomeIntent` | Handled by the bridge with "Standing by." and end the session. |
| `AMAZON.HelpIntent` | Speaks: "Say ask followed by any question, or say repeat, reset chat, status, or stop." |
| `AMAZON.FallbackIntent` | Handles unmatched speech. Currently the bridge returns a "try starting with..." prompt. |

---

## 4. Certificate choice

The endpoint must use a valid HTTPS certificate. Both topologies do:

- **InstaBox** (`*.instabox.tech`) and **cloudflared** (`*.trycloudflare.com`) are subdomains of a domain with a wildcard certificate.

So choose the subdomain option in the next step, not "self-signed".

---

## 5. Configure the HTTPS endpoint

1. Go to **Build → Endpoint** (or **Configuration** in some consoles).
2. Select **HTTPS**.
3. **Default** field: paste your endpoint URL.
   - Cloud: `https://8000-<your-sandbox-id>.instabox.tech/alexa`
   - Local: `https://<random-words>.trycloudflare.com/alexa`
4. **SSL certificate type:** select
   **My development endpoint is a sub-domain of a domain that has a wildcard certificate from a certificate authority**.
5. Click **Save Endpoints**.

**Verify the endpoint is reachable with the same request Alexa sends:**

```bash
curl -s -X POST https://8000-<your-sandbox-id>.instabox.tech/alexa \
  -H 'Content-Type: application/json' \
  -d '{"version":"1.0","session":{"sessionId":"console-check"},"request":{"type":"LaunchRequest"}}'
```

**Expected:** JSON containing `"text":"Buddy online. Say ask followed by your question."`

Replace the URL with `https://<random-words>.trycloudflare.com/alexa` if you're testing locally.

> **Endpoint changes:** if you stop the local tunnel, the old URL no longer works. A cloud endpoint only changes if you delete the InstaBox port publication.

---

## 6. Enable the skill for development

1. Go to the **Test** tab.
2. In the **Test is enabled for** dropdown, choose **Development**.
   - This makes the skill available on every device signed in to the same Amazon account, including the Versa 4.

---

## 7. Test in the Alexa Simulator

On the **Test** tab, type or speak into the simulator input box:

| You type | Expected response (speech and card) |
|---|---|
| `open buddy` | "Buddy online. Say ask followed by your question." |
| `ask buddy what is the capital of France` | A short answer that mentions Paris |
| `ask buddy status` | "Buddy bridge online in brief mode." |
| `ask buddy reset chat` | "Conversation context cleared." |
| `ask buddy exit` | "Standing by." and the session ends |

**Verify on the server:** in the cloud, watch the logs as you test:

```bash
instabox ssh <sandbox-name>
sudo journalctl -u buddy-alexa -f
```

Each request should log `AskJarvisIntent received query='...'`. Press `Ctrl+C` to stop following logs.

For local testing, watch the Uvicorn terminal from [02](02-local-macos-setup.md#3-start-the-bridge-on-00008000).

---

## 8. Make the skill available on your watch

The skill runs under the Amazon account on the Alexa app. To confirm it's enabled there:

1. Open the **Alexa** app on the phone paired to your Versa 4, with the same Amazon account.
2. Go to **More → Skills & Games → Your Skills → Dev**.
3. Find **Buddy** and confirm it's enabled.

Menu names change across Alexa app versions. If you can't find it, search for "Buddy" in *Skills & Games*.

Next step: [05 — Versa 4 experience and commands](05-versa4-experience-and-commands.md).

---

## Common console errors

| Symptom | Fix |
|---|---|
| "There was a problem with the requested skill's response" | Bridge error, or it's slower than ~8 seconds. Check `journalctl` and [06 — issue 5](06-troubleshooting-and-faq.md#5-alexa-8-second-timeout-after-instabox-wakes). |
| Endpoint rejects the certificate | Re-check the SSL option in step 5.4. Don't choose "self-signed". |
| Skill says "I don't know that one" | Build the model again, and check that the invocation name is exactly `buddy`. |

---

**Previous:** [03 — InstaBox cloud hosting](03-instabox-cloud-hosting.md) · **Next:** [05 — Versa 4 experience and commands](05-versa4-experience-and-commands.md)
