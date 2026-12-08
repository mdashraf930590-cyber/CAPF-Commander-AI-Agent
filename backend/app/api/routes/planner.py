from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile, get_current_user
from app.core.database import get_db
from app.models.models import StudySession, User, UserProfile
from app.schemas.schemas import (
    GeneratePlanRequest,
    ReorganizePlanRequest,
    StudySessionOut,
    StudySessionUpdate,
)
from app.services.planner_service import generate_daily_schedule, reorganize_remaining_day

router = APIRouter(prefix="/api/planner", tags=["planner"])


@router.get("/today", response_model=list[StudySessionOut])
def get_today_plan(
    target_date: date | None = None,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    day = target_date or date.today()
    sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == user.id, StudySession.session_date == day)
        .order_by(StudySession.start_time)
        .all()
    )
    if not sessions:
        sessions = generate_daily_schedule(db, user.id, profile, target_date=day, overwrite=False)
    return sessions


@router.get("/range", response_model=list[StudySessionOut])
def get_plan_range(
    start_date: date | None = None,
    days: int = 7,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    start = start_date or date.today()
    end = start + timedelta(days=max(1, min(days, 31)))
    return (
        db.query(StudySession)
        .filter(
            StudySession.user_id == user.id,
            StudySession.session_date >= start,
            StudySession.session_date <= end,
        )
        .order_by(StudySession.session_date, StudySession.start_time)
        .all()
    )


@router.post("/generate", response_model=list[StudySessionOut])
def generate_plan(
    payload: GeneratePlanRequest,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    return generate_daily_schedule(
        db,
        user.id,
        profile,
        target_date=payload.target_date,
        minimum_viable=payload.minimum_viable,
        overwrite=payload.overwrite,
    )


@router.post("/reorganize")
def reorganize_plan(
    payload: ReorganizePlanRequest,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    out = reorganize_remaining_day(
        db,
        user.id,
        profile,
        target_date=payload.target_date,
        missed_session_id=payload.missed_session_id,
        available_minutes_remaining=payload.available_minutes_remaining,
    )
    return {
        "reorganized_count": out["reorganized_count"],
        "deferred_count": out.get("deferred_count", 0),
        "message": out["message"],
        "sessions": [StudySessionOut.model_validate(s, from_attributes=True) for s in out["sessions"]],
    }


@router.patch("/sessions/{session_id}", response_model=StudySessionOut)
def update_session(
    session_id: int,
    payload: StudySessionUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = db.query(StudySession).filter_by(id=session_id, user_id=user.id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Study session not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(sess, k, v)
    sess.is_sample = False
    db.commit()
    db.refresh(sess)
    return sess
