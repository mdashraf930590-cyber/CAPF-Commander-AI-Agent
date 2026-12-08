from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.models.models import User, UserProfile
from app.schemas.schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services.fitness_service import generate_weekly_fitness_plan
from app.services.planner_service import generate_daily_schedule
from app.services.seed_service import (
    ALL_PRIORITY_SUBJECTS,
    ensure_demo_user,
    ensure_global_seed,
    ensure_user_syllabus_rows,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    ensure_global_seed(db)
    if db.query(User).filter(User.email == payload.email.lower().strip()).first():
        raise HTTPException(status_code=400, detail="Email is already registered")

    user = User(
        email=payload.email.lower().strip(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_demo_user=False,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        target_exam="UPSC CAPF AC 2027",
        exam_date=date(2027, 7, 4),
        notification_date=date(2027, 2, 17),
        daily_study_minutes=150,
        daily_pt_minutes=40,
        weak_subjects=ALL_PRIORITY_SUBJECTS.copy(),
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)

    ensure_user_syllabus_rows(db, user.id)
    generate_daily_schedule(db, user.id, profile, overwrite=False)
    generate_weekly_fitness_plan(db, user.id, profile, overwrite=False)

    token = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_demo_user=False,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_demo_user=user.is_demo_user,
    )


@router.post("/demo", response_model=TokenResponse)
def login_demo(db: Session = Depends(get_db)):
    user = ensure_demo_user(db)
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if profile:
        generate_daily_schedule(db, user.id, profile, overwrite=False)
        generate_weekly_fitness_plan(db, user.id, profile, overwrite=False)
    token = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_demo_user=True,
    )


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_demo_user=user.is_demo_user,
    )
