from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile, get_current_user
from app.core.database import get_db
from app.models.models import FitnessPlanSession, User, UserProfile, WorkoutLog
from app.schemas.schemas import WorkoutLogCreate
from app.services.fitness_service import compute_fitness_summary, generate_weekly_fitness_plan

router = APIRouter(prefix="/api/fitness", tags=["fitness"])


@router.get("/plan")
def get_fitness_plan(
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    today = date.today()
    rows = (
        db.query(FitnessPlanSession)
        .filter(
            FitnessPlanSession.user_id == user.id,
            FitnessPlanSession.plan_date >= today,
            FitnessPlanSession.plan_date <= today + timedelta(days=6),
        )
        .order_by(FitnessPlanSession.plan_date)
        .all()
    )
    if not rows:
        rows = generate_weekly_fitness_plan(db, user.id, profile, start_date=today, overwrite=False)
    return rows


@router.post("/plan/generate")
def regenerate_fitness_plan(
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    return generate_weekly_fitness_plan(db, user.id, profile, start_date=date.today(), overwrite=True)


@router.patch("/plan/{plan_id}/complete")
def toggle_plan_complete(
    plan_id: int,
    completed: bool = True,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.query(FitnessPlanSession).filter_by(id=plan_id, user_id=user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Fitness session not found")
    row.completed = completed
    db.commit()
    db.refresh(row)
    return row


@router.get("/summary")
def get_fitness_summary(
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    return compute_fitness_summary(db, user.id, profile)


@router.post("/logs")
def create_workout_log(
    payload: WorkoutLogCreate,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    pace = None
    if payload.distance_km > 0 and payload.duration_min > 0:
        pace = round(payload.duration_min / payload.distance_km, 2)

    log = WorkoutLog(
        user_id=user.id,
        log_date=payload.log_date or date.today(),
        plan_session_id=payload.plan_session_id,
        workout_type=payload.workout_type,
        duration_min=payload.duration_min,
        distance_km=payload.distance_km,
        pace_min_km=pace,
        run_100m_sec=payload.run_100m_sec,
        run_800m_sec=payload.run_800m_sec,
        long_jump_m=payload.long_jump_m,
        shot_put_m=payload.shot_put_m,
        pushups=payload.pushups,
        plank_sec=payload.plank_sec,
        rpe=payload.rpe,
        soreness_note=payload.soreness_note,
        is_sample=False,
    )
    db.add(log)
    if payload.plan_session_id:
        plan = db.query(FitnessPlanSession).filter_by(id=payload.plan_session_id, user_id=user.id).first()
        if plan:
            plan.completed = True

    db.commit()
    db.refresh(log)
    return {"log": log, "summary": compute_fitness_summary(db, user.id, profile)}
