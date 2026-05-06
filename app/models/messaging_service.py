from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from sqlalchemy.orm import Session

from app.models.message_log import (
    MessageLog,
    MessageChannel,
    MessageStatus,
    MessageType,
)
from app.models.user import User


# ─────────────────────────────────────────
# Exceptions
# ─────────────────────────────────────────

class MessagingError(Exception):
    """
    Raised when a message cannot be built or dispatched.
    Route handlers catch this and convert to HTTP 500/400.
    """
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


# ─────────────────────────────────────────
# Channel dispatcher stubs
# These are the ONLY functions you replace
# when wiring real providers (Twilio, SendGrid)
# Everything else stays exactly the same.
# ─────────────────────────────────────────

def _dispatch_sms(recipient: str, body: str) -> str:
    """
    MVP: logs instead of calling Twilio.
    Production: swap body with twilio_client.messages.create(...)
    Returns a provider reference string.
    """
    print(f"[SMS] → {recipient}: {body[:60]}...")
    return "mock-sms-ref"


def _dispatch_email(recipient: str, subject: str, body: str) -> str:
    """
    MVP: logs instead of calling SendGrid.
    Production: swap with sendgrid_client.send(...)
    Returns a provider reference string.
    """
    print(f"[EMAIL] → {recipient} | {subject}: {body[:60]}...")
    return "mock-email-ref"


def _dispatch_push(recipient: str, body: str) -> str:
    """
    MVP: logs instead of calling FCM.
    Production: swap with firebase_admin.messaging.send(...)
    Returns a provider reference string.
    """
    print(f"[PUSH] → {recipient}: {body[:60]}...")
    return "mock-push-ref"


# ─────────────────────────────────────────
# Core send function
# ─────────────────────────────────────────

def send(
    db: Session,
    *,
    channel: MessageChannel,
    message_type: MessageType,
    recipient_contact: str,
    body: str,
    subject: Optional[str] = None,
    patient_id: Optional[UUID] = None,
    sent_by: Optional[User] = None,
) -> MessageLog:
    """
    Single entry point for ALL outgoing messages in Followclaw.

    Flow:
      1. Create a MessageLog row with status=queued
      2. Attempt dispatch via the right channel stub
      3. On success → status=sent, stamp sent_at, store provider_ref
      4. On failure → status=failed, store error_detail
      5. Commit and return the log record

    This function never raises on dispatch failure — it records the
    failure and returns the log so callers can inspect the status.
    Callers that need to react to failure check log.status == "failed".
    """

    # ── Validate channel-specific requirements ──
    if channel == MessageChannel.email and not subject:
        raise MessagingError(
            "Subject is required for email messages",
            status_code=400,
        )

    # ── Step 1: create log entry ──
    log = MessageLog(
        patient_id=patient_id,
        sent_by_id=sent_by.id if sent_by else None,
        channel=channel,
        message_type=message_type,
        status=MessageStatus.queued,
        subject=subject,
        body=body,
        recipient_contact=recipient_contact,
    )
    db.add(log)
    db.flush()  # get the id without committing — useful for tracing

    # ── Step 2: dispatch ──
    try:
        provider_ref = _dispatch(
            channel=channel,
            recipient=recipient_contact,
            body=body,
            subject=subject,
        )
        # ── Step 3: mark sent ──
        log.status       = MessageStatus.sent
        log.sent_at      = datetime.now(timezone.utc)
        log.provider_ref = provider_ref

    except Exception as e:
        # ── Step 4: record failure — never swallow silently ──
        log.status       = MessageStatus.failed
        log.error_detail = str(e)
        print(f"[Messaging] Dispatch failed for log {log.id}: {e}")

    # ── Step 5: commit ──
    db.commit()
    db.refresh(log)
    return log


def _dispatch(
    channel: MessageChannel,
    recipient: str,
    body: str,
    subject: Optional[str],
) -> str:
    """Route to the correct channel dispatcher."""
    if channel == MessageChannel.sms:
        return _dispatch_sms(recipient, body)
    elif channel == MessageChannel.email:
        return _dispatch_email(recipient, subject or "", body)
    elif channel == MessageChannel.push:
        return _dispatch_push(recipient, body)
    else:
        raise MessagingError(f"Unknown channel: {channel}")


# ─────────────────────────────────────────
# Convenience wrappers
# Named functions make call sites readable
# ─────────────────────────────────────────

def send_sms(
    db: Session,
    *,
    phone: str,
    body: str,
    message_type: MessageType = MessageType.manual,
    patient_id: Optional[UUID] = None,
    sent_by: Optional[User] = None,
) -> MessageLog:
    """Send an SMS. Phone must include country code: +61XXXXXXXXX"""
    return send(
        db,
        channel=MessageChannel.sms,
        message_type=message_type,
        recipient_contact=phone,
        body=body,
        patient_id=patient_id,
        sent_by=sent_by,
    )


def send_email(
    db: Session,
    *,
    email: str,
    subject: str,
    body: str,
    message_type: MessageType = MessageType.manual,
    patient_id: Optional[UUID] = None,
    sent_by: Optional[User] = None,
) -> MessageLog:
    """Send an email."""
    return send(
        db,
        channel=MessageChannel.email,
        message_type=message_type,
        recipient_contact=email,
        body=body,
        subject=subject,
        patient_id=patient_id,
        sent_by=sent_by,
    )


def send_followup_reminder(
    db: Session,
    *,
    phone: str,
    patient_name: str,
    window_label: str,          # "24h", "7d", "30d"
    patient_id: Optional[UUID] = None,
) -> MessageLog:
    """
    System-generated follow-up reminder.
    Called by the scheduler — no sent_by user.
    """
    body = (
        f"Hi {patient_name}, this is a follow-up from your care team. "
        f"It has been {window_label} since your discharge. "
        f"How are you feeling? Reply with any concerns or call us directly."
    )
    return send_sms(
        db,
        phone=phone,
        body=body,
        message_type=MessageType.followup_reminder,
        patient_id=patient_id,
    )


def send_escalation_alert(
    db: Session,
    *,
    doctor_email: str,
    patient_name: str,
    response_text: str,
    sent_by: Optional[User] = None,
    patient_id: Optional[UUID] = None,
) -> MessageLog:
    """
    Alert sent to a doctor when triage flags a HIGH severity response.
    """
    return send_email(
        db,
        email=doctor_email,
        subject=f"[ACTION REQUIRED] High severity response — {patient_name}",
        body=(
            f"A follow-up response from {patient_name} has been flagged "
            f"as HIGH severity by the triage system.\n\n"
            f"Patient response:\n\"{response_text}\"\n\n"
            f"Please review and contact the patient immediately."
        ),
        message_type=MessageType.escalation_alert,
        patient_id=patient_id,
        sent_by=sent_by,
    )


# ─────────────────────────────────────────
# Query helpers
# ─────────────────────────────────────────

def get_logs_for_patient(
    db: Session,
    patient_id: UUID,
    limit: int = 50,
) -> list[MessageLog]:
    """Fetch message history for a patient, newest first."""
    return (
        db.query(MessageLog)
        .filter(
            MessageLog.patient_id == patient_id,
            MessageLog.is_deleted == False,  # noqa: E712
        )
        .order_by(MessageLog.created_at.desc())
        .limit(limit)
        .all()
    )


def get_failed_messages(db: Session, limit: int = 100) -> list[MessageLog]:
    """
    Fetch all failed messages.
    Used by the scheduler to retry failed sends.
    """
    return (
        db.query(MessageLog)
        .filter(MessageLog.status == MessageStatus.failed)
        .order_by(MessageLog.created_at.asc())
        .limit(limit)
        .all()
    )