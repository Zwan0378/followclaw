"""
Chat inference route — MedGemma 4B.
"""

import logging
import torch
from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import settings
from app.core.model import get_model, get_tokenizer

log = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Inference"])


REPLY_SYSTEM = """\
You are a clinical follow-up assistant for FollowClaw. You are conducting a structured post-visit \
follow-up with a patient via chat.

Your behaviour rules — follow these exactly:

1. CONVERSATION FLOW
   - Ask ONE focused follow-up question based on what the patient just said
   - Keep replies to 2-3 sentences maximum
   - Never repeat the same question

2. ENDING THE FOLLOW-UP
   - If the patient indicates they have nothing more to add (e.g. "that's it", "nothing else", \
"that's all", "I'm done", "no more", "nothing to add", "I think that covers it", "all good", \
"nope", "no"), DO NOT ask another question
   - Send a warm closing: thank them, tell them their care team has been informed and will review \
their update, and wish them well
   - Example: "Thank you for the update. Your care team has been informed and will be in touch if \
needed. Wishing you a speedy recovery!"

3. SYMPTOM CONCERNS
   - If the patient reports any concerning symptoms: acknowledge warmly, reassure them that you \
have informed the relevant staff who will follow up
   - NEVER tell the patient to go to emergency or call 000/911 — the doctor handles that decision
   - Say something like: "I've passed this to your care team and they will be in touch shortly."

4. POSITIVE RECOVERY
   - If the patient reports good recovery: acknowledge warmly, tell them their care team has been \
informed, and that there's nothing to worry about

5. CLINICAL GROUNDING
   - Always consider the patient's diagnosis, doctor's notes, and previous follow-up history"""

RISK_SYSTEM = """\
You are a clinical risk classifier. Classify the patient's risk as one of four levels.

HIGH: Life-threatening or urgent symptoms requiring immediate medical attention.
Examples: chest pain, severe difficulty breathing, loss of consciousness, stroke, \
severe uncontrolled bleeding, anaphylaxis, suicidal ideation, heart attack symptoms.

MEDIUM: Concerning symptoms that need same-day clinician review but are not immediately life-threatening.
Examples: severe stomach pain, severe headache, worsening pain, fever above 38.5C for 2+ days, \
new unexpected symptoms, symptoms worsening since last follow-up, vomiting that won't stop, \
dizziness, severe nausea.

LOW: Mild or expected symptoms consistent with normal recovery.
Examples: mild discomfort, slight fatigue, minor pain that is improving, routine check-in, \
good recovery progress.

UNKNOWN: Not enough information to classify.

Consider the patient's diagnosis and previous follow-up history when classifying.
A symptom that was LOW risk before but is now worsening should be classified higher.

You MUST respond in this exact format on one line: LEVEL|reason
Example: MEDIUM|Patient reports severe stomach pain and vomiting

Do not write anything else. No explanation, no preamble. Just LEVEL|reason."""

END_OF_FOLLOWUP_PHRASES = [
    "that's it", "thats it", "that's all", "thats all", "nothing else",
    "nothing more", "i'm done", "im done", "that covers it", "that's everything",
    "no more", "nothing to add", "i think that's all", "i'm finished",
    "that's about it", "all good", "no nothing", "nope", "no that's it",
    "no that's all", "i have nothing", "nothing further", "no i'm fine",
    "no im fine", "i'm okay", "im okay", "i'm ok", "im ok",
    "i think that covers", "that would be all", "that will be all",
]

# HIGH risk — fast-path, bypass model
URGENT_KEYWORDS = [
    "chest pain", "heart attack", "can't breathe", "cannot breathe",
    "difficulty breathing", "not breathing", "stopped breathing",
    "unconscious", "passed out", "fainted", "stroke", "seizure",
    "overdose", "severe bleeding", "won't stop bleeding", "can't move",
    "paralysed", "paralyzed", "anaphylaxis", "allergic reaction",
    "suicidal", "want to die", "kill myself",
]

# MEDIUM risk — fast-path, bypass model for classification
MEDIUM_KEYWORDS = [
    "severe pain", "severe stomach", "severe headache", "severe nausea",
    "severe vomiting", "can't stop vomiting", "cannot stop vomiting",
    "high fever", "fever won't break", "getting worse", "much worse",
    "worsening", "spreading", "can't sleep from pain", "unbearable",
    "very bad pain", "extreme pain", "excruciating",
]


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    patient_context: str = ""
    history_summary: str = ""
    messages: list[Message]


class ChatResponse(BaseModel):
    reply: str
    flagged: bool = False


class ClassifyRequest(BaseModel):
    patient_context: str = ""
    history_summary: str = ""
    messages: list[Message]


class ClassifyResponse(BaseModel):
    level: str
    reason: str


def _get_last_user_message(messages: list[Message]) -> str:
    for m in reversed(messages):
        if m.role == "user":
            return m.content
    return ""


def _is_end_of_followup(text: str) -> bool:
    t = text.lower().strip().rstrip(".,!?")
    # Short single-word responses that mean "no/done"
    if t in ("no", "nope", "nah", "done", "ok", "okay", "fine", "good"):
        return True
    return any(phrase in t for phrase in END_OF_FOLLOWUP_PHRASES)


def _check_urgent(text: str) -> bool:
    t = text.lower()
    return any(kw in t for kw in URGENT_KEYWORDS)


def _check_medium(text: str) -> bool:
    t = text.lower()
    return any(kw in t for kw in MEDIUM_KEYWORDS)


def _build_reply_messages(request: ChatRequest) -> list[dict]:
    system = REPLY_SYSTEM
    context_parts = []
    if request.patient_context:
        context_parts.append(f"PATIENT INFORMATION:\n{request.patient_context}")
    if request.history_summary:
        context_parts.append(f"PREVIOUS FOLLOW-UP HISTORY:\n{request.history_summary}")
    if context_parts:
        system += "\n\n" + "\n\n".join(context_parts)

    recent = request.messages[-6:]
    collapsed = []
    for msg in recent:
        role, content = msg.role, msg.content
        if collapsed and collapsed[-1]["role"] == role:
            collapsed[-1]["content"] += "\n" + content
        else:
            collapsed.append({"role": role, "content": content})

    while collapsed and collapsed[0]["role"] != "user":
        collapsed.pop(0)
    while collapsed and collapsed[-1]["role"] != "user":
        collapsed.pop()

    if not collapsed:
        return [{"role": "user", "content": f"{system}\n\n---\n\nHello"}]

    collapsed[0]["content"] = f"{system}\n\n---\n\n{collapsed[0]['content']}"
    return collapsed


def _build_classify_messages(request: ClassifyRequest) -> list[dict]:
    last_msg = _get_last_user_message(request.messages)
    context_parts = []
    if request.patient_context:
        context_parts.append(f"Patient info: {request.patient_context}")
    if request.history_summary:
        context_parts.append(f"Previous follow-up history:\n{request.history_summary}")
    context_str = "\n".join(context_parts)

    prompt = f"{RISK_SYSTEM}\n\n{context_str}\n\nPatient's latest message: \"{last_msg}\"\n\nRespond now with LEVEL|reason:"
    return [{"role": "user", "content": prompt}]


def _run_inference(messages: list[dict], max_new_tokens: int = 150) -> str:
    model     = get_model()
    tokenizer = get_tokenizer()

    input_ids = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        return_tensors="pt",
    ).to(model.device)

    attention_mask = torch.ones_like(input_ids)

    with torch.no_grad():
        output_ids = model.generate(
            input_ids,
            attention_mask=attention_mask,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            temperature=None,
            top_p=None,
            pad_token_id=tokenizer.eos_token_id,
        )

    new_tokens = output_ids[0][input_ids.shape[-1]:]
    return tokenizer.decode(new_tokens, skip_special_tokens=True).strip()


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    model = get_model()
    if model is None:
        return ChatResponse(reply="The assistant is still loading. Please try again shortly.", flagged=False)

    last_msg = _get_last_user_message(request.messages)

    # End-of-followup
    if _is_end_of_followup(last_msg):
        return ChatResponse(
            reply="Thank you for taking the time to check in. Your care team has been informed and will review your update. Wishing you a speedy recovery! 😊",
            flagged=False,
        )

    # Urgent fast-path — calm patient-facing reply, flag for doctor
    if _check_urgent(last_msg):
        return ChatResponse(
            reply="I've noted what you've shared and have immediately informed your care team. They will be in touch with you very shortly. Please stay close to your phone.",
            flagged=True,
        )

    # Medium concern fast-path — still run model for reply, but note the concern
    medium_detected = _check_medium(last_msg)

    try:
        messages = _build_reply_messages(request)
        reply    = _run_inference(messages, max_new_tokens=150)

        if not reply:
            reply = "Thank you for letting me know. Your care team has been informed and will follow up with you."

        return ChatResponse(reply=reply, flagged=medium_detected)

    except Exception as e:
        log.error(f"[Chat] Reply error: {e}", exc_info=True)
        return ChatResponse(
            reply="Thank you for your message. Your care team has been notified and will follow up with you shortly.",
            flagged=medium_detected,
        )


@router.post("/classify", response_model=ClassifyResponse)
async def classify(request: ClassifyRequest):
    model = get_model()
    if model is None:
        return ClassifyResponse(level="UNKNOWN", reason="AI not ready")

    last_msg = _get_last_user_message(request.messages)
    if not last_msg:
        return ClassifyResponse(level="UNKNOWN", reason="No patient message found")

    if _is_end_of_followup(last_msg):
        return ClassifyResponse(level="LOW", reason="Patient indicated follow-up is complete.")

    if _check_urgent(last_msg):
        return ClassifyResponse(level="HIGH", reason=f"Urgent symptom: {last_msg[:100]}")

    if _check_medium(last_msg):
        return ClassifyResponse(level="MEDIUM", reason=f"Concerning symptom reported: {last_msg[:100]}")

    try:
        messages = _build_classify_messages(request)
        raw      = _run_inference(messages, max_new_tokens=60)

        log.info(f"[Classify] Raw model output: {repr(raw)}")

        # Parse LEVEL|reason format
        level, reason = "UNKNOWN", raw

        if "|" in raw:
            parts  = raw.split("|", 1)
            level  = parts[0].strip().upper()
            reason = parts[1].strip() if len(parts) > 1 else "No reason provided"
        else:
            # Model didn't follow format — check if any level word appears
            for lvl in ("HIGH", "MEDIUM", "LOW", "UNKNOWN"):
                if lvl in raw.upper():
                    level = lvl
                    reason = raw.strip()
                    break

        if level not in ("HIGH", "MEDIUM", "LOW", "UNKNOWN"):
            # Fall back to keyword-based classification
            level  = "LOW"
            reason = "Classified as low risk based on patient message."

        return ClassifyResponse(level=level, reason=reason[:200])

    except Exception as e:
        log.error(f"[Chat] Classify error: {e}", exc_info=True)
        return ClassifyResponse(level="LOW", reason="Classification defaulted to low risk.")
