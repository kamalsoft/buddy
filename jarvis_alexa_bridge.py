import asyncio
import logging
import os
from typing import Dict, List
from fastapi import FastAPI, HTTPException, Request
from openjarvis import Jarvis

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("buddy-alexa-bridge")

app = FastAPI()
jarvis_client = Jarvis()

ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "Buddy").strip()
ALEXA_SKILL_ID = os.getenv("ALEXA_SKILL_ID", "").strip()

SESSION_LAST_REPLY: Dict[str, str] = {}
SESSION_CONCISE: Dict[str, bool] = {}
SESSION_HISTORY: Dict[str, List[str]] = {}


def alexa_response(
    text: str,
    end_session: bool = False,
    reprompt_text: str = "Say ask followed by your question, or say stop.",
) -> dict:
    clean_text = (text or "Done.").strip()
    response: dict = {
        "outputSpeech": {"type": "PlainText", "text": clean_text},
        "card": {"type": "Simple", "title": ASSISTANT_NAME, "content": clean_text},
        "shouldEndSession": end_session,
    }
    if not end_session:
        response["reprompt"] = {
            "outputSpeech": {"type": "PlainText", "text": reprompt_text}
        }
    return {"version": "1.0", "response": response}


def ask_openjarvis_sync(session_id: str, prompt: str) -> str:
    concise = SESSION_CONCISE.get(session_id, True)
    history = SESSION_HISTORY.get(session_id, [])
    style_instruction = (
        f"You are {ASSISTANT_NAME}, a friendly personal assistant on a smartwatch. "
        "Answer in 1 to 2 short spoken sentences with no markdown or bullet points."
        if concise
        else f"You are {ASSISTANT_NAME}, a friendly personal assistant on a smartwatch. "
        "Answer clearly for spoken audio with no markdown symbols."
    )
    recent_context = "\n".join(history[-6:])
    # Built outside the f-string: backslashes inside f-string expressions need Python 3.12+.
    context_block = f"Recent context:\n{recent_context}\n" if recent_context else ""
    full_prompt = f"{style_instruction}\n{context_block}User: {prompt}"
    reply = str(jarvis_client.ask(full_prompt)).strip()
    if not reply:
        reply = f"{ASSISTANT_NAME} returned an empty reply."
    SESSION_HISTORY[session_id] = (history + [f"User: {prompt}", f"{ASSISTANT_NAME}: {reply}"])[-6:]
    SESSION_LAST_REPLY[session_id] = reply
    return reply


def handle_local_commands(session_id: str, raw_query: str) -> tuple[bool, str, bool]:
    normalized = raw_query.lower().strip().rstrip(".!?")
    if normalized in {"reset", "reset chat", "reset memory", "new chat"}:
        SESSION_HISTORY.pop(session_id, None)
        SESSION_LAST_REPLY.pop(session_id, None)
        return True, "Conversation context cleared.", False
    if normalized in {"repeat", "say that again"}:
        return True, SESSION_LAST_REPLY.get(session_id, "Nothing to repeat yet."), False
    if normalized in {"brief mode", "short mode"}:
        SESSION_CONCISE[session_id] = True
        return True, "Switched to brief replies.", False
    if normalized in {"detail mode", "detailed mode"}:
        SESSION_CONCISE[session_id] = False
        return True, "Switched to detailed replies.", False
    if normalized in {"status", "bridge status"}:
        mode = "brief" if SESSION_CONCISE.get(session_id, True) else "detailed"
        return True, f"{ASSISTANT_NAME} bridge online in {mode} mode.", False
    if normalized in {"exit", "goodbye", "bye"}:
        return True, "Standing by.", True
    return False, "", False


@app.get("/")
async def health_check():
    return {
        "status": "ok",
        "assistant": ASSISTANT_NAME,
        "backend": "openjarvis-sdk",
        "gemini_key_loaded": bool(os.getenv("GEMINI_API_KEY")),
    }


def _dig(data: object, *keys: str) -> object:
    """Walk nested dicts safely; returns None if any level is missing or not a dict."""
    for key in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


@app.post("/alexa")
async def handle_alexa(request: Request):
    try:
        body = await request.json()
    except ValueError:
        raise HTTPException(status_code=400, detail="Request body must be JSON.")
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Request body must be a JSON object.")

    # Reject requests meant for a different skill. Set ALEXA_SKILL_ID in .env to enable.
    if ALEXA_SKILL_ID:
        app_id = _dig(body, "context", "System", "application", "applicationId") or _dig(
            body, "session", "application", "applicationId"
        )
        if app_id != ALEXA_SKILL_ID:
            raise HTTPException(status_code=403, detail="Unknown skill.")

    req = body.get("request")
    if not isinstance(req, dict):
        return alexa_response("I didn't catch that. Say ask followed by your question.")
    req_type = req.get("type", "")
    session_id = _dig(body, "session", "sessionId") or "default-session"

    if req_type == "LaunchRequest":
        SESSION_CONCISE.setdefault(session_id, True)
        return alexa_response(f"{ASSISTANT_NAME} online. Say ask followed by your question.")

    if req_type == "SessionEndedRequest":
        return {"version": "1.0", "response": {"shouldEndSession": True}}

    if req_type == "IntentRequest":
        intent = req.get("intent", {})
        intent_name = intent.get("name", "")

        if intent_name in ("AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"):
            return alexa_response("Standing by.", end_session=True)

        if intent_name == "AMAZON.HelpIntent":
            return alexa_response("Say ask followed by any question, or say repeat, reset chat, status, or stop.")

        if intent_name == "AskJarvisIntent":
            user_query = str(_dig(intent, "slots", "query", "value") or "").strip()
            logger.info("AskJarvisIntent received query=%r", user_query)
            if not user_query:
                return alexa_response("I didn't catch that. Say ask followed by your question.")

            handled, local_reply, end_now = handle_local_commands(session_id, user_query)
            if handled:
                return alexa_response(local_reply, end_session=end_now)

            try:
                reply = await asyncio.wait_for(
                    asyncio.to_thread(ask_openjarvis_sync, session_id, user_query),
                    timeout=6.5,
                )
            except asyncio.TimeoutError:
                logger.warning("Timed out waiting for OpenJarvis SDK")
                reply = f"{ASSISTANT_NAME} took too long to think. Try a shorter question."
            except Exception as exc:
                logger.exception("OpenJarvis SDK error: %s", exc)
                reply = f"{ASSISTANT_NAME} hit an error processing that request."

            return alexa_response(reply)

        return alexa_response("I didn't catch that. Try starting with give me, what is, how do I, or ask.")

    return alexa_response("Ready.")
