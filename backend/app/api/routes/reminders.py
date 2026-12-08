from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import Reminder, User
from app.schemas.schemas import ReminderOut, ReminderResponseIn
from app.services.notification_service import process_reminder_tick, respond_to_reminder

router = APIRouter(prefix="/api/reminders", tags=["reminders"])


@router.get("", response_model=list[ReminderOut])
def list_reminders(
    status: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Reminder).filter(Reminder.user_id == user.id)
    if status:
        q = q.filter(Reminder.status == status)
    return q.order_by(Reminder.scheduled_for.desc()).limit(40).all()


@router.post("/tick")
async def trigger_reminder_tick(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await process_reminder_tick(db, user_id=user.id)


@router.post("/{reminder_id}/respond", response_model=ReminderOut)
def respond_reminder(
    reminder_id: int,
    payload: ReminderResponseIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = respond_to_reminder(
        db,
        user.id,
        reminder_id,
        completed=payload.completed,
        actual_minutes=payload.actual_minutes,
        difficulty=payload.difficulty,
        snooze_minutes=payload.snooze_minutes,
    )
    if not rem:
        raise HTTPException(status_code=404, detail="Reminder not found")
    return rem
