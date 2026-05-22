import json
import logging
import re
from typing import Iterable

from anthropic import Anthropic, APIError

from app.core.config import settings
from app.message.models import Message, MessageDirection, RiskLevel


log = logging.getLogger(__name__)

# Single client instance - connection pooling lives inside the SDK.
_client: Anthropic | None = None


def _get_client() -> Anthropic | None:
    """
    Returns the Anthropic client, lazily constructed.
    Returns None when no API key is configured - callers should treat
    this as 'AI offline' and use a fallback path.
    """
    global _client
    if _client is None:
        if not settings.ANTHROPIC_API_KEY:
            return None
        _client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    return _client


# ------------------------------------------------------------------
# Prompt templates
# ------------------------------------------------------------------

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
- Keep replies SHORT - 2 to 3 sentences, max ~50 words.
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
             Examples: persistent fever above 38.5 degrees C for 2+ days,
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
Output the JSON object and NOTHING else. Even in emergencies, do not write advice, instructions, lists, or any text outside the JSON.
"""


# ------------------------------------------------------------------
# History formatting
# ------------------------------------------------------------------

def _to_anthropic_messages(history: Iterable[Message]) -> list[dict]:
    """
    Convert our DB Message rows into the role/content shape Anthropic
    expects.

    Anthropic's API requires messages to alternate strictly user/assistant
    and start with user. We collapse consecutive same-role messages into
    one to satisfy this - concatenating their content with newlines.
    """
    raw = [
        {
            "role": "user" if m.direction == MessageDirection.inbound else "assistant",
            "content": m.content,
        }
        for m in history
    ]

    collapsed: list[dict] = []
    for msg in raw:
        if collapsed and collapsed[-1]["role"] == msg["role"]:
            collapsed[-1]["content"] += "\n" + msg["content"]
        else:
            collapsed.append(msg)

    while collapsed and collapsed[0]["role"] != "user":
        collapsed.pop(0)

    return collapsed


# ------------------------------------------------------------------
# Public API
# ------------------------------------------------------------------

def generate_patient_reply(history: list[Message]) -> str:
    """
    Generate the AI's next reply to the patient.
    Falls back to a polite static message if the AI is offline.
    """
    messages = _to_anthropic_messages(history)
    if not messages:
        return "Hi! I'm here to help with your follow-up. How are you feeling today?"

    client = _get_client()
    if client is None:
        return (
            "Thanks for your message! Our AI is in maintenance mode right now. "
            "A member of your care team will follow up with you shortly."
        )

    try:
        resp = client.messages.create(
            model=settings.ANTHROPIC_MODEL_REPLY,
            max_tokens=300,
            system=PATIENT_REPLY_SYSTEM,
            messages=messages,
            temperature=0.4,
        )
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
    Returns 'unknown' when the AI is offline.
    """
    messages = _to_anthropic_messages(history)
    if not messages:
        return {"level": RiskLevel.unknown, "reason": "No patient input yet."}

    client = _get_client()
    if client is None:
        return {"level": RiskLevel.unknown, "reason": "AI risk assessment is offline"}

    # The classifier sees the patient/assistant transcript. When the last
    # turn is the assistant (e.g. the nurse ended with a follow-up question),
    # the model can read the conversation as "waiting for the patient" and
    # return an empty end_turn response with no content blocks at all.
    # Appending an explicit user instruction guarantees the final message is
    # a user turn that demands the JSON, so the model always classifies.
    classifier_messages = list(messages)
    instruction = (
        "Based on the conversation above, classify the patient's current "
        "risk now. Output only the single JSON object, nothing else."
    )
    if classifier_messages[-1]["role"] == "user":
        classifier_messages[-1] = {
            "role": "user",
            "content": classifier_messages[-1]["content"] + "\n\n" + instruction,
        }
    else:
        classifier_messages.append({"role": "user", "content": instruction})

    try:
        resp = client.messages.create(
            model=settings.ANTHROPIC_MODEL_RISK,
            max_tokens=512,
            system=RISK_CLASSIFIER_SYSTEM,
            messages=classifier_messages,
            temperature=0,
        )
        parts = []
        for block in resp.content:
            if getattr(block, "type", None) == "text":
                parts.append(block.text)
        raw = "".join(parts).strip()

        # Diagnostic: if the model returned no text, log what we actually got
        # so we can see why (stop_reason, block types) instead of guessing.
        if not raw:
            block_types = [getattr(b, "type", "?") for b in resp.content]
            log.warning(
                "Risk classifier returned no text. stop_reason=%r block_types=%r",
                getattr(resp, "stop_reason", "?"),
                block_types,
            )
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
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()

    # The model usually returns pure JSON, but sometimes wraps it in stray
    # prose, a leading "---", or trailing commentary despite instructions.
    # Try a direct parse first; if that fails, extract the first {...} block.
    parsed = None
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
            except json.JSONDecodeError:
                parsed = None

    if parsed is None:
        log.warning("Could not parse risk JSON: %r", raw[:200])
        return {"level": RiskLevel.unknown, "reason": "Could not parse classifier output"}

    level_str = str(parsed.get("level", "unknown")).lower().strip()
    reason    = str(parsed.get("reason", "")).strip() or "No reason provided"

    try:
        level = RiskLevel(level_str)
    except ValueError:
        log.warning("Unknown risk level %r, falling back to unknown", level_str)
        level = RiskLevel.unknown

    return {"level": level, "reason": reason}
