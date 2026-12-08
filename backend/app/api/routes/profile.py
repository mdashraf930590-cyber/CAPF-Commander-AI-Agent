from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile, get_current_user
from app.core.database import get_db
from app.core.security import mask_secret
from app.models.models import User, UserProfile
from app.schemas.schemas import ProfileOut, ProfileUpdate
from app.services.seed_service import clear_sample_data

router = APIRouter(prefix="/api/profile", tags=["profile"])


def _serialize_profile(profile: UserProfile) -> ProfileOut:
    masked = {k: mask_secret(v) for k, v in (profile.api_keys or {}).items() if v}
    return ProfileOut(
        target_exam=profile.target_exam,
        exam_date=profile.exam_date,
        notification_date=profile.notification_date,
        daily_study_minutes=profile.daily_study_minutes,
        daily_pt_minutes=profile.daily_pt_minutes,
        availability_mode=profile.availability_mode,
        wake_time=profile.wake_time,
        sleep_time=profile.sleep_time,
        work_start=profile.work_start,
        work_end=profile.work_end,
        preferred_study_window=profile.preferred_study_window,
        syllabus_level=profile.syllabus_level,
        weak_subjects=profile.weak_subjects or [],
        pet_category=profile.pet_category,
        pst_region_category=profile.pst_region_category,
        fitness_baseline=profile.fitness_baseline,
        preferred_language=profile.preferred_language,
        essay_medium=profile.essay_medium,
        llm_provider=profile.llm_provider,
        llm_model=profile.llm_model,
        ollama_base_url=profile.ollama_base_url,
        ollama_model=profile.ollama_model,
        masked_api_keys=masked,
        srs_intervals_days=profile.srs_intervals_days or [1, 3, 7, 15, 30],
        pomodoro_focus_min=profile.pomodoro_focus_min,
        pomodoro_break_min=profile.pomodoro_break_min,
        require_human_approval=profile.require_human_approval,
        notification_channels=profile.notification_channels or {},
        streak_days=profile.streak_days,
        longest_streak_days=profile.longest_streak_days,
    )


@router.get("", response_model=ProfileOut)
def get_profile(profile: UserProfile = Depends(get_current_profile)):
    return _serialize_profile(profile)


@router.put("", response_model=ProfileOut)
def update_profile(
    payload: ProfileUpdate,
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    new_keys = data.pop("api_keys", None)
    new_channels = data.pop("notification_channels", None)

    for k, v in data.items():
        setattr(profile, k, v)

    if new_keys is not None:
        merged_keys = dict(profile.api_keys or {})
        for prov, val in new_keys.items():
            # Keep existing key if frontend sent masked placeholder or empty unless explicitly cleared
            if val and "*" not in val:
                merged_keys[prov] = val.strip()
            elif val == "":
                merged_keys.pop(prov, None)
        profile.api_keys = merged_keys

    if new_channels is not None:
        merged_ch = dict(profile.notification_channels or {})
        merged_ch.update(new_channels)
        profile.notification_channels = merged_ch

    db.commit()
    db.refresh(profile)
    return _serialize_profile(profile)


@router.post("/clear-sample")
def wipe_sample_data(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deleted = clear_sample_data(db, user.id)
    return {"status": "ok", "deleted": deleted}
