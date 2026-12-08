from datetime import date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.data.capf_syllabus_seed import OFFICIAL_EXAM_INFO
from app.models.models import FitnessPlanSession, UserProfile, WorkoutLog


def get_pet_benchmarks(profile: UserProfile) -> dict[str, Any]:
    cat = (profile.pet_category or "male").lower()
    if cat not in ("male", "female"):
        cat = "male"
    std = OFFICIAL_EXAM_INFO["pet_standards"][cat]
    return {
        "category": cat,
        "pst_region": profile.pst_region_category,
        "standards": std,
        "targets_human": {
            "100m": f"<= {std['100m_sec']} sec",
            "800m": f"<= {int(std['800m_sec'] // 60)}m {int(std['800m_sec'] % 60):02d}s",
            "long_jump": f">= {std['long_jump_m']} m (3 chances)",
            "shot_put": (
                f">= {std['shot_put_m']} m ({std['shot_put_kg']} kg, 3 chances)"
                if std["shot_put_m"]
                else "Not Applicable (Female)"
            ),
        },
    }


def generate_weekly_fitness_plan(
    db: Session,
    user_id: int,
    profile: UserProfile,
    start_date: date | None = None,
    overwrite: bool = True,
) -> list[FitnessPlanSession]:
    """Generate a safe, progressive 7-day PET conditioning plan calibrated to Male/Female standards
    and user's baseline + recent fatigue (RPE).
    """
    start = start_date or date.today()
    end = start + timedelta(days=6)
    if overwrite:
        db.query(FitnessPlanSession).filter(
            FitnessPlanSession.user_id == user_id,
            FitnessPlanSession.plan_date >= start,
            FitnessPlanSession.plan_date <= end,
        ).delete()
        db.flush()

    baseline = (profile.fitness_baseline or "beginner").lower()
    is_male = (profile.pet_category or "male").lower() == "male"

    # Check recent RPE to protect against overtraining/shin splints
    recent_logs = (
        db.query(WorkoutLog)
        .filter(WorkoutLog.user_id == user_id)
        .order_by(WorkoutLog.log_date.desc())
        .limit(3)
        .all()
    )
    high_fatigue = len(recent_logs) >= 2 and sum(l.rpe for l in recent_logs) / len(recent_logs) >= 8.0

    if baseline == "beginner":
        phase = "Phase 1: Aerobic Base, Joint Mobility & Run-Walk Progression"
        base_km = 2.0 if not high_fatigue else 1.5
    elif baseline == "moderate":
        phase = "Phase 2: 800m Pace Intervals & Sprint Mechanics"
        base_km = 3.2 if not high_fatigue else 2.4
    else:
        phase = "Phase 3: PET Specificity (800m/100m/Jump/Shot Put Trials)"
        base_km = 4.0 if not high_fatigue else 3.0

    dur_cap = min(profile.daily_pt_minutes or 40, 60)

    template_days = [
        {
            "workout_type": "Endurance Base & Breathing Rhythm",
            "focus_event": "800m Stamina",
            "warmup": "6 min: ankle circles, calf raises, leg swings, walking lunges, 200m brisk walk.",
            "main": (
                f"Run-walk intervals: 5x (3 min easy jog + 1 min brisk walk) targeting {base_km} km total at conversational pace."
                if baseline == "beginner"
                else f"Steady aerobic run {base_km} km focusing on nasal-oral rhythm + 3x 60m relaxed strides."
            ),
            "cooldown": "6 min: hamstring, quad, hip-flexor & Achilles stretch + 500ml water.",
            "dist": base_km,
            "intensity": "low-moderate" if high_fatigue else "moderate",
        },
        {
            "workout_type": "Strength, Core & Upper-Body Power",
            "focus_event": "Shot Put & Posture" if is_male else "Core & Sprint Power",
            "warmup": "5 min: arm circles, thoracic rotations, scapular push-ups, glute bridges.",
            "main": (
                "3 rounds: 10-15 incline/standard push-ups, 15 bodyweight squats, 30s forearm plank, 12 lunges/leg, 10 medicine-ball/wall chest passes."
                if is_male
                else "3 rounds: 10-12 modified/full push-ups, 15 squats, 35s forearm plank, 12 glute bridges, 20s hollow hold."
            ),
            "cooldown": "5 min: shoulder opener, child's pose, cobra stretch & deep breathing.",
            "dist": 0.0,
            "intensity": "moderate",
        },
        {
            "workout_type": "800m Pace Intervals",
            "focus_event": "800m Target Pace",
            "warmup": "8 min: slow 400m jog, A-skips, B-skips, high knees, butt kicks, 2x 40m accelerations.",
            "main": (
                "4x 200m at controlled brisk effort (60-65s each) with 90s walk recovery between reps."
                if baseline == "beginner"
                else "3x 400m at target 800m race pace (1m45s-1m55s male / 2m10s-2m20s female) with 2 min walk recovery."
            ),
            "cooldown": "7 min: slow 300m walk + calf foam-roll/stretch to prevent shin splints.",
            "dist": 1.6,
            "intensity": "moderate" if high_fatigue else "moderate-high",
        },
        {
            "workout_type": "Active Recovery, Mobility & Flexibility",
            "focus_event": "Injury Prevention & Recovery",
            "warmup": "5 min: diaphragmatic breathing & gentle neck/spine mobilization.",
            "main": "20 min brisk walk + hip mobility flow (90/90 stretch, pigeon pose, ankle dorsiflexion drills, cat-cow).",
            "cooldown": "5 min mindfulness & hydration check.",
            "dist": 1.5,
            "intensity": "recovery",
        },
        {
            "workout_type": "100m Sprint Mechanics & Explosive Jump Prep",
            "focus_event": "100m & Long Jump",
            "warmup": "8 min: dynamic skipping, pogo hops, ankle stiffness drills, progressive build-ups.",
            "main": (
                "4x 60m acceleration runs (80-85% effort, full 2 min walk-back rest) + 6 standing broad jumps + 4 short-approach run-up marks for Long Jump."
            ),
            "cooldown": "6 min: hip flexor, calf, and lower-back stretch.",
            "dist": 1.0,
            "intensity": "moderate-high" if not high_fatigue else "moderate",
        },
        {
            "workout_type": "Long Jump Technique & Shot Put / Core Conditioning",
            "focus_event": "Long Jump & Shot Put" if is_male else "Long Jump & Agility",
            "warmup": "7 min: wrist/shoulder prep, hip openers, bounding skips.",
            "main": (
                "Long Jump: 5 controlled run-ups focusing on takeoff board accuracy + hip drive. Shot Put (7.26 kg or progressive 4-5 kg first for beginners): 6 standing throws focusing on 40-degree release & leg drive."
                if is_male
                else "Long Jump: 6 controlled run-ups focusing on takeoff board accuracy & knee drive + 3x 30s side planks & mountain climbers."
            ),
            "cooldown": "6 min: forearm, shoulder, and hamstring stretches.",
            "dist": 0.8,
            "intensity": "moderate",
        },
        {
            "workout_type": "Sunday Time-Trial / Full Rest Evaluation",
            "focus_event": "Baseline Progress Check",
            "warmup": "6 min gentle mobility walk.",
            "main": "Every 2nd week: record 800m & 100m timed check (never max-effort if sore). Alternate weeks: Complete Rest & 20-min light stretch.",
            "cooldown": "Review weekly hydration, sleep (7+ hrs) and shin/knee comfort.",
            "dist": 1.0,
            "intensity": "low",
        },
    ]

    safety_note = (
        "Fatigue guardrail active (recent RPE >= 8): volume tapered by 20% to prevent shin splints & tendon overload."
        if high_fatigue
        else "Run on grass/mud/synthetic track whenever possible; wear cushioned running shoes and never skip warm-up."
    )

    created: list[FitnessPlanSession] = []
    for offset, tmpl in enumerate(template_days):
        plan_dt = start + timedelta(days=offset)
        row = FitnessPlanSession(
            user_id=user_id,
            plan_date=plan_dt,
            week_number=1,
            phase=phase,
            workout_type=tmpl["workout_type"],
            focus_event=tmpl["focus_event"],
            warmup=tmpl["warmup"],
            main_workout=tmpl["main"],
            cooldown=tmpl["cooldown"],
            target_duration_min=dur_cap,
            target_distance_km=tmpl["dist"],
            intensity_level=tmpl["intensity"],
            safety_note=safety_note,
            completed=False,
            is_sample=False,
        )
        db.add(row)
        created.append(row)

    db.commit()
    for r in created:
        db.refresh(r)
    return created


def compute_fitness_summary(db: Session, user_id: int, profile: UserProfile) -> dict[str, Any]:
    bench = get_pet_benchmarks(profile)
    std = bench["standards"]
    logs = (
        db.query(WorkoutLog)
        .filter(WorkoutLog.user_id == user_id)
        .order_by(WorkoutLog.log_date.desc())
        .all()
    )

    best_100m = min((l.run_100m_sec for l in logs if l.run_100m_sec is not None), default=None)
    best_800m = min((l.run_800m_sec for l in logs if l.run_800m_sec is not None), default=None)
    best_lj = max((l.long_jump_m for l in logs if l.long_jump_m is not None), default=None)
    best_sp = max((l.shot_put_m for l in logs if l.shot_put_m is not None), default=None)

    total_km = round(sum(l.distance_km for l in logs), 2)
    total_min = sum(l.duration_min for l in logs)

    readiness_checks = []
    if best_100m is not None:
        readiness_checks.append(best_100m <= std["100m_sec"])
    if best_800m is not None:
        readiness_checks.append(best_800m <= std["800m_sec"])
    if best_lj is not None:
        readiness_checks.append(best_lj >= std["long_jump_m"])
    if std["shot_put_m"] is not None and best_sp is not None:
        readiness_checks.append(best_sp >= std["shot_put_m"])

    return {
        "benchmarks": bench,
        "personal_bests": {
            "run_100m_sec": best_100m,
            "run_800m_sec": best_800m,
            "long_jump_m": best_lj,
            "shot_put_m": best_sp,
        },
        "gaps": {
            "run_100m_gap_sec": round(best_100m - std["100m_sec"], 2) if best_100m else None,
            "run_800m_gap_sec": round(best_800m - std["800m_sec"], 1) if best_800m else None,
            "long_jump_gap_m": round(std["long_jump_m"] - best_lj, 2) if best_lj else None,
            "shot_put_gap_m": (
                round(std["shot_put_m"] - best_sp, 2)
                if (best_sp and std["shot_put_m"])
                else None
            ),
        },
        "total_distance_km": total_km,
        "total_workout_minutes": total_min,
        "events_clearing_target": sum(1 for c in readiness_checks if c),
        "logs": logs,
    }
