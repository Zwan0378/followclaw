"""
AI service — two completely separate concerns:

  1. generate_patient_reply(history) → str
     The patient-facing voice. Empathetic, brief, never diagnostic.

  2. assess_risk(history) → {"level": ..., "reason": ...}
     The clinical-facing voice. Cold, structured, JSON output.

We deliberately use TWO separate API calls instead of one combined prompt.
Reasons:
  - Different temperature + max_tokens budgets per task
  - Risk classifier never bleeds into patient reply (and vice versa)
  - We can swap models independently (cheap model for replies, smart
    model for risk) once cost matters

Both functions are sync wrappers around the official Anthropic SDK.
We catch exceptions and return safe fallbacks so the bot never crashes
on a transient API failure.
"""

import json
import logging
from typing import Iterable

from anthropic import Anthropic, APIError

from app.core.config import settings
from app.models.conversation import Message, MessageDirection, RiskLevel


log = logging.getLogger(__name__)

# Single client instance — connection pooling lives inside the SDK.
# Lazily constructed so the module imports cleanly even if the API key
# isn't set yet (useful in tests).
_client: Anthropic | None = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        if not settings.ANTHROPIC_API_KEY:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. "
                "Add it to backend/.env before calling the AI service."
            )
        _client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    return _client


# ─────────────────────────────────────────
# Prompt templates
# ─────────────────────────────────────────

PATIENT_REPLY_SYSTEM = """\
You are a healthcare triage assistant for Followclaw, a post-discharge
patient follow-up service. You speak with patients via a chat interface.

Your role:
- Listen empathetically to the patient's concerns.
- Ask ONE clarifying question at a time when more info is needed.
- Use plain language, no medical jargon.
- Be warm but professional, like a caring nurse.
- NEVER diagnose, prescribe, or give specific medical advice.
- If symptoms sound serious, gently suggest contacting their doctor or
  emergency services.
- Keep replies SHORT — 2 to 3 sentences, max ~50 words.
- Reply in the SAME language the patient is using.

Important: You are NOT a doctor. You collect information so a real
doctor can review the conversation. Never claim to be human.
"""


RISK_CLASSIFIER_SYSTEM = """\
You are a clinical risk classifier. Read the conversation between a
patient and a triage assistant. Classify the patient's CURRENT risk
level based on what they have reported so far.

Risk levels:
- "high":    Symptoms suggest urgent attention is needed. Examples:
             chest pain, severe shortness of breath, signs of stroke,
             severe bleeding, suicidal ideation, severe allergic
             reaction, sepsis-like symptoms, sudden severe headache,
             loss of consciousness.
- "medium":  Concerning symptoms warranting same-day clinician review.
             Examples: persistent fever above 38.5°C for 2+ days,
             worsening pain not improving with usual measures,
             medication side effects, post-surgical concerns that
             aren't acute.
- "low":     Routine post-discharge questions, mild symptoms expected
             during recovery, general check-ins, wellbeing reports.
- "unknown": Not enough information yet to classify. Use this only when
             the patient has said almost nothing (e.g. just "hi").

Output ONLY a single JSON object on one line. No prose, no preamble,
no markdown fences. Schema:

{"level": "low" | "medium" | "high" | "unknown", "reason": "<one sentence, max 25 words, clinical justification>"}
"""


# ─────────────────────────────────────────
# History formatting
# ─────────────────────────────────────────

def _to_anthropic_messages(history: Iterable[Message]) -> list[dict]:
    """
    Convert our DB Message rows into the role/content shape Anthropic
    expects. Inbound (patient → us) becomes "user", outbound (AI → patient)
    becomes "assistant".

    Anthropic's API requires messages to alternate strictly user/assistant
    and start with user. We collapse consecutive same-role messages into
    one to satisfy this — concatenating their content with newlines.
    """
    raw = [
        {
            "role": "user" if m.direction == MessageDirection.inbound else "assistant",
            "content": m.content,
        }
        for m in history
    ]

    # Collapse consecutive same-role messages
    collapsed: list[dict] = []
    for msg in raw:
        if collapsed and collapsed[-1]["role"] == msg["role"]:
            collapsed[-1]["content"] += "\n" + msg["content"]
        else:
            collapsed.append(msg)

    # The very first message MUST be from the user. If history starts
    # with assistant (shouldn't happen in our flow, but guard anyway),
    # drop the leading assistant turn.
    while collapsed and collapsed[0]["role"] != "user":
        collapsed.pop(0)

    return collapsed


# ─────────────────────────────────────────
# Public API
# ─────────────────────────────────────────

def generate_patient_reply(history: list[Message]) -> str:
    """
    Generate the AI's next reply to the patient.
    history  — chronological list of Message rows for this conversation
               (inbound + outbound), oldest first. Should END on an
               inbound message (the one we're replying to).
    Returns plain text, ready to send via Telegram.
    On API failure, returns a safe generic acknowledgement so the bot
    doesn't go silent.
    """
    messages = _to_anthropic_messages(history)
    if not messages:
        return "Hi — I'm here to help with your follow-up. How are you feeling today?"

    try:
        resp = _get_client().messages.create(
            model=settings.ANTHROPIC_MODEL_REPLY,
            max_tokens=300,
            system=PATIENT_REPLY_SYSTEM,
            messages=messages,
            temperature=0.4,   # warmer than risk classifier, but not chatty
        )
        # Extract text from the first content block
        for block in resp.content:
            if getattr(block, "type", None) == "text":
                return block.text.strip()
        return "Thanks for letting me know. Could you tell me a bit more?"
    except APIError as e:
        log.error("Anthropic reply error: %s", e)
        return (
            "Thanks for your message. I'm having a small hiccup on my end "
            "but a member of your care team will follow up shortly."
        )


def assess_risk(history: list[Message]) -> dict:
    """
    Classify the conversation's current risk.
    Returns a dict: {"level": RiskLevel, "reason": str}

    On any parsing or API failure, returns:
      {"level": RiskLevel.unknown, "reason": "Risk assessment unavailable"}
    so the caller can keep going.
    """
    messages = _to_anthropic_messages(history)
    if not messages:
        return {"level": RiskLevel.unknown, "reason": "No patient input yet."}

    try:
        resp = _get_client().messages.create(
            model=settings.ANTHROPIC_MODEL_RISK,
            max_tokens=200,
            system=RISK_CLASSIFIER_SYSTEM,
            messages=messages,
            temperature=0,   # deterministic: same input → same classification
        )
        raw = ""
        for block in resp.content:
            if getattr(block, "type", None) == "text":
                raw = block.text.strip()
                break
    except APIError as e:
        log.error("Anthropic risk error: %s", e)
        return {"level": RiskLevel.unknown, "reason": "Risk assessment unavailable"}

    return _parse_risk_json(raw)


def _parse_risk_json(raw: str) -> dict:
    """
    Defensive JSON parsing. The model is prompted to return pure JSON, but
    occasionally it adds markdown fences or stray prose. We strip those
    and fall back to 'unknown' on any failure so the bot stays alive.
    """
    if not raw:
        return {"level": RiskLevel.unknown, "reason": "Empty response from classifier"}

    cleaned = raw.strip()
    # Strip markdown code fences if the model added them despite instructions
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        # remove leading "json\n" if present
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()

    try:
        parsed = json.loads(cleaned)
        level_str = str(parsed.get("level", "unknown")).lower().strip()
        reason    = str(parsed.get("reason", "")).strip() or "No reason provided"

        # Coerce to enum, default to unknown if model returned an unexpected value
        try:
            level = RiskLevel(level_str)
        except ValueError:
            log.warning("Unknown risk level %r, falling back to unknown", level_str)
            level = RiskLevel.unknown

        return {"level": level, "reason": reason}
    except json.JSONDecodeError:
        log.warning("Could not parse risk JSON: %r", raw[:200])
        return {"level": RiskLevel.unknown, "reason": "Could not parse classifier output"}
