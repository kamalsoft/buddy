# 05 — Fitbit Versa 4 experience and commands

> **Previous:** [04 — Alexa skill configuration](04-alexa-skill-configuration.md) · **Next:** [06 — Troubleshooting and FAQ](06-troubleshooting-and-faq.md)

This guide covers using Buddy on the watch: how to invoke it, how it replies, and every spoken command the current bridge understands.

---

## 1. Enable Alexa on the Versa 4

1. Pair the Versa 4 with the Fitbit app on your phone, and update the watch firmware.
2. In the Fitbit app, open your Versa 4, then the **Alexa** app or feature. Sign in with the same Amazon account that owns the Buddy skill.
3. Confirm the watch can start Alexa from the side button.

Menu names change between Fitbit app versions. If you can't find Alexa, search the app for "Alexa".

**Verify:** press the side button, then say *"Open Buddy"*. You should hear *"Buddy online. Say ask followed by your question."*

---

## 2. The wake-name journey

The invocation name is the word that triggers Buddy. It's the hardest part of voice on a watch, because the watch microphone is small and the phrase has to be short.

| Stage | Name tried | Outcome |
|---|---|---|
| 1 | **"Open Jarvis"** | Starting name for the first local prototype on a MacBook. |
| 2 | **"Hello Buddy"** | Too long. Four syllables (*Hel-lo Bud-dy*) are slow to say into a watch microphone. |
| 3 | Short modern names: *Koda, Vex, Atlas, Axon, Zeno, Nyx, Kai, Sol* | Explored as shorter alternatives. |
| 4 | Tamil and nature names: *Kavi, Nila, Oli, Arivu, Kurinji, Thendral, Mugil, Kadir, Thunai, Maram* | Explored as alternatives. |
| 5 | Latin names: *Lux, Solis, Aura, Silva, Comes, Vita* | Explored as alternatives. |
| 6 | **"Ignis"** | Tested on the watch. Pronunciation and recognition were awkward. |
| 7 | **"Buddy"** (chosen) | Two crisp, natural syllables (*Bud-dy*). Both the speaker and the Versa 4 microphone catch it right away. |

**Why it works:** the name is two easy syllables with a clear stop between them, and it doesn't sound like everyday speech.

**Setting it:** the invocation name lives in the Alexa skill ([04 — step 2](04-alexa-skill-configuration.md#2-set-the-invocation-name-to-buddy)). The name Buddy uses in replies is `ASSISTANT_NAME=Buddy` in `.env`.

---

## 3. How to talk to Buddy

Two ways to start a request:

| Say | What happens |
|---|---|
| *"Open Buddy"* | Buddy greets you and waits. |
| *"Ask Buddy \<question\>"* | Buddy answers the question. |

Buddy is designed for short answers. The bridge tells the model to reply in **one or two short spoken sentences with no Markdown or bullet points**, so the speech sounds natural. Each reply also appears as a card in the Alexa app.

Example (illustrative; the real wording depends on Gemini):

- You: *"Ask Buddy how do I boil an egg"*
- Buddy: *"Put the egg in boiling water for about nine minutes for a hard boil, then cool it in cold water."*

### Brief and detailed replies

- **Brief mode** (the default): one or two sentences.
- **Detail mode**: a fuller spoken answer, still without Markdown.

Switch with the commands below. The setting is kept per session.

### Conversation memory

Buddy keeps the last six entries for each session (three of your questions and three replies), so follow-up questions work. Say `reset chat` to clear it. Memory lives in the bridge's RAM, so a restart clears it too.

---

## 4. Spoken commands

These commands run locally on the bridge. They don't call Gemini, so they respond at once. Phrases are matched in lowercase, with trailing `.`, `!` and `?` removed.

| Say | Response | Notes |
|---|---|---|
| `reset`, `reset chat`, `reset memory`, `new chat` | "Conversation context cleared." | Clears this session's history and last reply. |
| `repeat`, `say that again` | Repeats the last reply | Says "Nothing to repeat yet." if there is none. |
| `brief mode`, `short mode` | "Switched to brief replies." | Default. |
| `detail mode`, `detailed mode` | "Switched to detailed replies." | Longer spoken answers. |
| `status`, `bridge status` | "Buddy bridge online in brief mode." (or "detailed") | Shows the current reply mode. |
| `exit`, `goodbye`, `bye` | "Standing by." | Ends the session. |

Alexa's built-in intents are also handled:

| Say | Response |
|---|---|
| "Stop", "cancel", "go home" | "Standing by." and the session ends |
| "Help" | "Say ask followed by any question, or say repeat, reset chat, status, or stop." |

Anything else goes to Gemini. For example, *"Ask Buddy remind me in 10 minutes"* is a question for the model, not a reminder. The bridge has no reminder feature (see section 7).

---

## 5. Test the local commands

These checks don't need Gemini. Run them against your local bridge or the cloud endpoint:

```bash
curl -s -X POST http://127.0.0.1:8000/alexa \
  -H 'Content-Type: application/json' \
  -d '{"version":"1.0","session":{"sessionId":"cmd-test"},"request":{"type":"IntentRequest","intent":{"name":"AskJarvisIntent","slots":{"query":{"name":"query","value":"brief mode"}}}}}'
```

**Expected:** `"text":"Switched to brief replies."`

Change `"value"` to other commands from the table to test them. Use the same `sessionId` as before to see `status` reflect the mode you set.

---

## 6. Replies that reset or repeat

Check memory handling in one session. Use the same `sessionId` for each request:

```bash
for q in "detail mode" "status" "brief mode" "status"; do
  curl -s -X POST http://127.0.0.1:8000/alexa -H 'Content-Type: application/json' \
    -d "{\"version\":\"1.0\",\"session\":{\"sessionId\":\"mode-test\"},\"request\":{\"type\":\"IntentRequest\",\"intent\":{\"name\":\"AskJarvisIntent\",\"slots\":{\"query\":{\"name\":\"query\",\"value\":\"$q\"}}}}}" \
    | grep -o '"text":"[^"]*"'
done
```

**Expected:**

```text
"text":"Switched to detailed replies."
"text":"Buddy bridge online in detailed mode."
"text":"Switched to brief replies."
"text":"Buddy bridge online in brief mode."
```

---

## 7. Wrist notifications (not in the current bridge)

Earlier versions of the bridge could push messages to your phone and wrist through [ntfy.sh](https://ntfy.sh), with commands such as `send to watch`, `remind me in N minutes` and a `POST /notify` endpoint. **The current `jarvis_alexa_bridge.py` has none of that code.** It doesn't read `NTFY_TOPIC_URL`, and it doesn't have `/notify`, reminders or the send commands.

Consequences for you:

- Don't follow ntfy setup steps from older notes. Nothing will be sent.
- `NTFY_TOPIC_URL` in `.env.example` is reserved and has no effect. Leave it commented out.
- Reminders are not available. Use your phone's own alarm or reminder app.

If you want wrist notifications back, the feature has to be added to the bridge. That change is outside these docs.

---

## 8. Quick reference card

```text
Open Buddy                          → greeting
Ask Buddy <question>                → answer (1–2 spoken sentences)
Ask Buddy reset chat                → clear conversation
Ask Buddy repeat                    → say the last reply again
Ask Buddy brief mode / detail mode  → reply length
Ask Buddy status                    → reply mode
Ask Buddy exit                      → standing by, session ends
```

---

**Previous:** [04 — Alexa skill configuration](04-alexa-skill-configuration.md) · **Next:** [06 — Troubleshooting and FAQ](06-troubleshooting-and-faq.md)
