import smtplib
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import Reminder, StudySession, UserProfile


async def dispatch_external_notification(
    profile: UserProfile, title: str, message: str
) -> list[str]:
    """Send notifications through any verified & enabled external channels (SMTP / Telegram)."""
    settings = get_settings()
    channels = profile.notification_channels or {}
    delivered: list[str] = ["in_app"]

    if channels.get("email_enabled") and channels.get("email_to") and settings.smtp_host:
        try:
            msg = EmailMessage()
            msg["Subject"] = f"[CAPF COMMANDER] {title}"
            msg["From"] = settings.smtp_from or settings.smtp_user
            msg["To"] = channels["email_to"]
            msg.set_content(message)
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=6) as server:
                server.starttls()
                if settings.smtp_user and settings.smtp_password:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
            delivered.append("email")
        except Exception:
            pass

    tg_token = settings.telegram_bot_token
    tg_chat = channels.get("telegram_chat_id") or settings.telegram_chat_id
    if channels.get("telegram_enabled") and tg_token and tg_chat:
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                resp = await client.post(
                    f"https://api.telegram.org/bot{tg_token}/sendMessage",
                    json={"chat_id": tg_chat, "text": f"*{title}*\n{message}", "parse_mode": "Markdown"},
                )
                if resp.status_code == 200:
                    delivered.append("telegram")
        except Exception:
            pass

    return delivered


async def process_reminder_tick(db: Session, user_id: int | None = None) -> dict[str, Any]:
    """Intelligent reminder state machine:
    1. Fires pending pre/start reminders whose scheduled_for <= now.
    2. Detects overdue sessions (end_time passed & still planned/in_progress) and creates
       at most 2 intelligent follow-ups with 20-minute cooldown (never meaningless spam).
    """
    now = datetime.now(timezone.utc)
    q = db.query(Reminder).filter(Reminder.status == "pending", Reminder.scheduled_for <= now)
    if user_id is not None:
        q = q.filter(Reminder.user_id == user_id)

    fired = 0
    for rem in q.all():
        profile = db.query(UserProfile).filter(UserProfile.user_id == rem.user_id).first()
        rem.status = "sent"
        rem.sent_at = now
        rem.last_nudge_at = now
        if profile:
            await dispatch_external_notification(profile, rem.title, rem.message)
        fired += 1

    # Check overdue sessions
    today = now.date()
    sess_q = db.query(StudySession).filter(
        StudySession.session_date == today,
        StudySession.status.in_(["planned", "rescheduled"]),
    )
    if user_id is not None:
        sess_q = sess_q.filter(StudySession.user_id == user_id)

    escalated = 0
    for sess in sess_q.all():
        end_dt = datetime.combine(
            sess.session_date,
            datetime.strptime(sess.end_time, "%H:%M").time(),
        ).replace(tzinfo=timezone.utc)
        if now >= end_dt + timedelta(minutes=10):
            existing_overdue = (
                db.query(Reminder)
                .filter(
                    Reminder.study_session_id == sess.id,
                    Reminder.reminder_type == "overdue",
                )
                .first()
            )
            if not existing_overdue:
                db.add(
                    Reminder(
                        user_id=sess.user_id,
                        study_session_id=sess.id,
                        reminder_type="overdue",
                        scheduled_for=now,
                        sent_at=now,
                        last_nudge_at=now,
                        followup_count=1,
                        status="escalated",
                        channel="in_app",
                        title=f"Check-in: Did you complete '{sess.title}'?",
                        message=(
                            f"Scheduled slot {sess.start_time}-{sess.end_time} has passed. "
                            f"Reply with whether you completed it, minutes studied, or if we should reorganize your remaining day."
                        ),
                        is_sample=False,
                    )
                )
                escalated += 1
            elif (
                existing_overdue.status in ("sent", "escalated")
                and existing_overdue.followup_count < 2
                and existing_overdue.last_nudge_at
                and (now - existing_overdue.last_nudge_at) >= timedelta(minutes=25)
            ):
                existing_overdue.followup_count += 1
                existing_overdue.last_nudge_at = now
                existing_overdue.message = (
                    f"Gentle follow-up (#2) for '{sess.title}': Was there a difficulty or schedule conflict? "
                    f"Mark Complete or tap Reorganize Day so your streak stays protected."
                )
                escalated += 1

    db.commit()
    return {"fired": fired, "escalated": escalated, "checked_at": now.isoformat()}


def respond_to_reminder(
    db: Session,
    user_id: int,
    reminder_id: int,
    completed: bool,
    actual_minutes: int,
    difficulty: str,
    snooze_minutes: int | None = None,
) -> Reminder | None:
    rem = db.query(Reminder).filter_by(id=reminder_id, user_id=user_id).first()
    if not rem:
        return None

    now = datetime.now(timezone.utc)
    if snooze_minutes and snooze_minutes > 0:
        rem.status = "pending"
        rem.scheduled_for = now + timedelta(minutes=snooze_minutes)
        rem.user_response = {"snoozed_minutes": snooze_minutes}
        db.commit()
        db.refresh(rem)
        return rem

    rem.status = "resolved"
    rem.user_response = {
        "completed": completed,
        "actual_minutes": actual_minutes,
        "difficulty": difficulty,
        "responded_at": now.isoformat(),
    }

    if rem.study_session_id:
        sess = db.query(StudySession).filter_by(id=rem.study_session_id, user_id=user_id).first()
        if sess:
            if completed:
                sess.status = "completed"
                sess.actual_minutes = actual_minutes or sess.planned_minutes
                sess.difficulty_note = difficulty
            else:
                sess.status = "missed"
                sess.actual_minutes = actual_minutes
                sess.difficulty_note = difficulty

    db.commit()
    db.refresh(rem)
    return rem


def build_ics_calendar(db: Session, user_id: int) -> str:
    """Generate RFC 5545 .ics calendar feed for today and upcoming sessions (works with Google Calendar/Apple Calendar)."""
    today = date.today()
    sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == user_id, StudySession.session_date >= today)
        .order_by(StudySession.session_date, StudySession.start_time)
        .all()
    )
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CAPF COMMANDER//UPSC CAPF AC Planner//EN",
        "CALSCALE:GREGORIAN",
    ]
    for s in sessions:
        dt_start = datetime.combine(s.session_date, datetime.strptime(s.start_time, "%H:%M").time())
        dt_end = datetime.combine(s.session_date, datetime.strptime(s.end_time, "%H:%M").time())
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:capf-session-{s.id}@capfcommander.local",
                f"DTSTART:{dt_start.strftime('%Y%m%dT%H%M%S')}",
                f"DTEND:{dt_end.strftime('%Y%m%dT%H%M%S')}",
                f"SUMMARY:[CAPF] {s.title}",
                f"DESCRIPTION:Subject: {s.subject} | Technique: {s.technique}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)


async def test_integration_channel(profile: UserProfile, channel: str) -> dict[str, Any]:
    settings = get_settings()
    if channel == "smtp":
        if not settings.smtp_host or not (profile.notification_channels or {}).get("email_to"):
            return {
                "ok": False,
                "channel": "smtp",
                "detail": "SMTP_HOST in .env and your recipient email in Settings are both required before testing.",
            }
        delivered = await dispatch_external_notification(
            profile, "SMTP Integration Test", "CAPF COMMANDER SMTP notification channel is active!"
        )
        return {
            "ok": "email" in delivered,
            "channel": "smtp",
            "detail": "Test email sent!" if "email" in delivered else "SMTP connection failed. Verify host/port/app-password.",
        }
    if channel == "telegram":
        chat_id = (profile.notification_channels or {}).get("telegram_chat_id") or settings.telegram_chat_id
        if not settings.telegram_bot_token or not chat_id:
            return {
                "ok": False,
                "channel": "telegram",
                "detail": "TELEGRAM_BOT_TOKEN in .env and Telegram Chat ID in Settings are required.",
            }
        delivered = await dispatch_external_notification(
            profile, "Telegram Integration Test", "CAPF COMMANDER Telegram bot is connected!"
        )
        return {
            "ok": "telegram" in delivered,
            "channel": "telegram",
            "detail": "Telegram message sent!" if "telegram" in delivered else "Telegram API returned an error. Check bot token & chat ID.",
        }
    if channel == "google_calendar":
        if not settings.google_client_id or not settings.google_client_secret:
            return {
                "ok": False,
                "channel": "google_calendar",
                "detail": "Google OAuth Client ID/Secret not configured in .env. You can download the live .ics calendar feed right now or follow the OAuth setup guide.",
            }
        return {
            "ok": True,
            "channel": "google_calendar",
            "detail": "Google OAuth credentials detected. Ready for OAuth consent flow.",
        }
    return {"ok": False, "channel": channel, "detail": f"Unknown channel '{channel}'."}
