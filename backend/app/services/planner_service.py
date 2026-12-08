from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.models import (
    Reminder,
    StudySession,
    SyllabusNode,
    UserProfile,
    UserSyllabusProgress,
)


def _to_minutes(hhmm: str) -> int:
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def _to_hhmm(total_minutes: int) -> str:
    total_minutes = total_minutes % (24 * 60)
    return f"{total_minutes // 60:02d}:{total_minutes % 60:02d}"


def _pick_priority_nodes(db: Session, user_id: int, profile: UserProfile, limit: int = 4) -> list[tuple[SyllabusNode, UserSyllabusProgress]]:
    rows = (
        db.query(SyllabusNode, UserSyllabusProgress)
        .join(UserSyllabusProgress, UserSyllabusProgress.node_id == SyllabusNode.id)
        .filter(UserSyllabusProgress.user_id == user_id)
        .all()
    )
    weak_set = {s.lower() for s in (profile.weak_subjects or [])}

    def score_item(pair: tuple[SyllabusNode, UserSyllabusProgress]) -> float:
        node, prog = pair
        if prog.status == "completed" and prog.mastery_score >= 85:
            return -10.0
        score = float(node.weightage_priority) * 3.0
        if any(w in node.subject.lower() for w in weak_set):
            score += 4.0
        if prog.status == "needs_revision":
            score += 5.0
        elif prog.status == "in_progress":
            score += 3.5
        elif prog.status == "not_started":
            score += 2.0
        score += min(prog.lapse_count * 1.5, 6.0)
        return score

    ranked = sorted(rows, key=score_item, reverse=True)
    # Interleave distinct subjects
    chosen: list[tuple[SyllabusNode, UserSyllabusProgress]] = []
    seen_subjects: set[str] = set()
    for pair in ranked:
        if pair[0].subject not in seen_subjects:
            chosen.append(pair)
            seen_subjects.add(pair[0].subject)
        if len(chosen) >= limit:
            break
    if len(chosen) < limit:
        for pair in ranked:
            if pair not in chosen:
                chosen.append(pair)
            if len(chosen) >= limit:
                break
    return chosen


def generate_daily_schedule(
    db: Session,
    user_id: int,
    profile: UserProfile,
    target_date: date | None = None,
    minimum_viable: bool = False,
    overwrite: bool = True,
) -> list[StudySession]:
    """Generate a burnout-safe, interleaved daily timetable aligned with user's routine,
    weak subjects, spaced repetition due items, and PT requirements.
    """
    day = target_date or date.today()
    if overwrite:
        db.query(StudySession).filter(
            StudySession.user_id == user_id,
            StudySession.session_date == day,
            StudySession.is_locked.is_(False),
        ).delete()
        db.flush()
    else:
        existing = (
            db.query(StudySession)
            .filter(StudySession.user_id == user_id, StudySession.session_date == day)
            .order_by(StudySession.start_time)
            .all()
        )
        if existing:
            return existing

    # Respect user capacity (Working/College default = 150m study + 40m PT; MVP = 60m study + 20m mobility)
    study_budget = 60 if minimum_viable else min(profile.daily_study_minutes, 420)
    pt_budget = 20 if minimum_viable else min(profile.daily_pt_minutes, 90)

    wake_min = _to_minutes(profile.wake_time or "06:00")
    work_start_min = _to_minutes(profile.work_start or "09:30")
    work_end_min = _to_minutes(profile.work_end or "18:00")
    sleep_min = _to_minutes(profile.sleep_time or "23:00")

    is_weekend = day.weekday() >= 5
    is_sunday = day.weekday() == 6

    # Count due revisions
    due_revs = (
        db.query(SyllabusNode, UserSyllabusProgress)
        .join(UserSyllabusProgress, UserSyllabusProgress.node_id == SyllabusNode.id)
        .filter(
            UserSyllabusProgress.user_id == user_id,
            UserSyllabusProgress.next_revision_date.is_not(None),
            UserSyllabusProgress.next_revision_date <= day,
        )
        .all()
    )

    priority_nodes = _pick_priority_nodes(db, user_id, profile, limit=4)
    sessions: list[StudySession] = []

    def add_block(
        start_m: int,
        dur_m: int,
        title: str,
        category: str,
        subject: str,
        objectives: list[str],
        technique: str,
        node_id: int | None = None,
    ) -> int:
        end_m = start_m + dur_m
        sess = StudySession(
            user_id=user_id,
            session_date=day,
            start_time=_to_hhmm(start_m),
            end_time=_to_hhmm(end_m),
            planned_minutes=dur_m,
            title=title,
            category=category,
            subject=subject,
            syllabus_node_id=node_id,
            objectives=objectives,
            technique=technique,
            status="planned",
            is_mvp=minimum_viable,
            is_sample=False,
        )
        db.add(sess)
        sessions.append(sess)
        return end_m

    # Morning Block (after wake + 15 min freshen up)
    cursor = wake_min + 15
    # 1. Morning PT / PET Conditioning
    if pt_budget > 0:
        pt_title = (
            "Morning Mobility & Core Activation (Busy-Day MVP)"
            if minimum_viable
            else f"CAPF PET Conditioning ({profile.fitness_baseline.title()} - {profile.pet_category.title()})"
        )
        cursor = add_block(
            cursor,
            pt_budget,
            pt_title,
            "pt",
            "PST & PET Fitness",
            [
                "5-min dynamic joint warm-up",
                "Progressive 800m / aerobic stamina block",
                "Cooldown static stretch + hydration",
            ],
            "Progressive Overload + Recovery",
        )
        cursor += 15  # shower/recovery buffer

    # Allocate morning study before work/college if time permits
    morning_window = (work_start_min - 30) - cursor if not is_weekend else 120
    morning_study = min(study_budget, max(0, morning_window))
    remaining_study = study_budget

    if morning_study >= 25:
        ca_dur = min(30 if not minimum_viable else 20, morning_study)
        cursor = add_block(
            cursor,
            ca_dur,
            "Morning Current Affairs + Daily 10 MCQs",
            "current_affairs",
            "Current Events",
            [
                "Read PIB / Defence / Economy CAPF digest",
                "Link news to static Polity/Geography",
                "Attempt today's 10-15 CAPF MCQs",
            ],
            "Active Recall Quiz",
        )
        remaining_study -= ca_dur
        if remaining_study >= 25 and (cursor + 30) <= (work_start_min - 20):
            rev_dur = min(30, remaining_study)
            rev_title = (
                f"Spaced Repetition: {due_revs[0][0].chapter}"
                if due_revs
                else "Flashcards & Mistake Notebook Recall"
            )
            cursor = add_block(
                cursor + 5,
                rev_dur,
                rev_title,
                "revision",
                due_revs[0][0].subject if due_revs else "Revision & Memory",
                [
                    "Recall key articles/facts before opening notes",
                    "Rate flashcard confidence 1-5",
                ],
                "Spaced Repetition (1/3/7/15/30d)",
                node_id=due_revs[0][0].id if due_revs else None,
            )
            remaining_study -= rev_dur

    # Evening Block (after work/college + 30 min decompression)
    evening_cursor = (wake_min + 210) if is_weekend else (work_end_min + 30)
    evening_limit = sleep_min - 45

    if remaining_study > 0 and evening_cursor < evening_limit:
        if minimum_viable:
            dur = min(remaining_study, 40)
            node = priority_nodes[0][0] if priority_nodes else None
            add_block(
                evening_cursor,
                dur,
                f"MVP Focus: {node.chapter if node else 'Core GS Active Recall'}",
                "study",
                node.subject if node else "Indian Polity and Economy",
                (node.micro_objectives[:2] if node else ["1 Pomodoro + 5 recall questions"]),
                "Minimum Viable Consistency",
                node_id=node.id if node else None,
            )
        else:
            # Split remaining study across up to 2 interleaved Pomodoro blocks + Sunday weekly test/Paper II
            slot_idx = 0
            while remaining_study >= 25 and evening_cursor + 25 <= evening_limit and slot_idx < 3:
                if is_sunday and slot_idx == 1:
                    dur = min(remaining_study, 50)
                    evening_cursor = add_block(
                        evening_cursor,
                        dur,
                        "Sunday Weekly Reinforcement Test + Paper II Essay/Precis",
                        "mock",
                        "Paper II (Essay & Language)",
                        [
                            "Attempt timed 25-MCQ weekly mixed recall",
                            "Draft 1 structured 300-word CAPF essay or precis",
                        ],
                        "Timed Simulation + Rubric Review",
                    )
                    remaining_study -= dur
                elif slot_idx == 0 and due_revs and not any(s.category == "revision" for s in sessions):
                    dur = min(remaining_study, 30)
                    node = due_revs[0][0]
                    evening_cursor = add_block(
                        evening_cursor,
                        dur,
                        f"Spaced Revision: {node.chapter}",
                        "revision",
                        node.subject,
                        node.micro_objectives[:2],
                        "Spaced Repetition + Flashcards",
                        node_id=node.id,
                    )
                    remaining_study -= dur
                else:
                    dur = min(remaining_study, 50)
                    node = priority_nodes[slot_idx % len(priority_nodes)][0] if priority_nodes else None
                    evening_cursor = add_block(
                        evening_cursor,
                        dur,
                        f"{node.subject}: {node.chapter}" if node else "Core GS Deep Study",
                        "study",
                        node.subject if node else "General Studies",
                        (node.micro_objectives if node else ["Read concept", "Solve 10 MCQs"]),
                        f"Pomodoro ({profile.pomodoro_focus_min}/{profile.pomodoro_break_min}) + Active Recall",
                        node_id=node.id if node else None,
                    )
                    remaining_study -= dur

                evening_cursor += 10  # break between blocks
                slot_idx += 1

    db.flush()
    _sync_reminders_for_sessions(db, user_id, sessions)
    db.commit()
    for s in sessions:
        db.refresh(s)
    return sessions


def _sync_reminders_for_sessions(db: Session, user_id: int, sessions: list[StudySession]) -> None:
    session_ids = [s.id for s in sessions]
    if session_ids:
        db.query(Reminder).filter(Reminder.study_session_id.in_(session_ids)).delete(
            synchronize_session=False
        )

    for s in sessions:
        if s.category == "break":
            continue
        start_dt = datetime.combine(
            s.session_date,
            datetime.strptime(s.start_time, "%H:%M").time(),
        ).replace(tzinfo=timezone.utc)
        pre_dt = start_dt - timedelta(minutes=10)
        db.add(
            Reminder(
                user_id=user_id,
                study_session_id=s.id,
                reminder_type="pre",
                scheduled_for=pre_dt,
                status="pending",
                channel="in_app",
                title=f"Upcoming in 10 min: {s.title}",
                message=f"Prepare materials for {s.subject} ({s.start_time}-{s.end_time}). Focus method: {s.technique}.",
                is_sample=False,
            )
        )
        db.add(
            Reminder(
                user_id=user_id,
                study_session_id=s.id,
                reminder_type="start",
                scheduled_for=start_dt,
                status="pending",
                channel="in_app",
                title=f"Start Now: {s.title}",
                message=f"Your {s.planned_minutes}-min block has started. Click Start Session to begin tracking.",
                is_sample=False,
            )
        )


def reorganize_remaining_day(
    db: Session,
    user_id: int,
    profile: UserProfile,
    target_date: date | None = None,
    missed_session_id: int | None = None,
    available_minutes_remaining: int | None = None,
) -> dict[str, Any]:
    """Reallocate missed or pending sessions into remaining safe evening slots without disturbing completed work."""
    day = target_date or date.today()
    sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == user_id, StudySession.session_date == day)
        .order_by(StudySession.start_time)
        .all()
    )

    if missed_session_id:
        for s in sessions:
            if s.id == missed_session_id and s.status != "completed":
                s.status = "missed"

    # Gather incomplete sessions to reschedule
    to_reschedule = [s for s in sessions if s.status in ("planned", "missed") and not s.is_locked]
    if not to_reschedule:
        return {"reorganized_count": 0, "message": "All sessions are already completed or locked.", "sessions": sessions}

    # Prioritize: revision > current_affairs > pt > study > mock
    cat_priority = {"revision": 1, "current_affairs": 2, "pt": 3, "study": 4, "mock": 5}
    to_reschedule.sort(key=lambda x: cat_priority.get(x.category, 6))

    now_local = datetime.now()
    now_min = now_local.hour * 60 + now_local.minute if day == date.today() else _to_minutes(profile.work_end)
    work_end_min = _to_minutes(profile.work_end or "18:00")
    sleep_min = _to_minutes(profile.sleep_time or "23:00")

    cursor = max(now_min + 10, work_end_min + 15 if now_min < work_end_min and day.weekday() < 5 else now_min + 10)
    hard_cap_min = sleep_min - 30
    budget = available_minutes_remaining or max(45, min(profile.daily_study_minutes, hard_cap_min - cursor))

    reorganized = 0
    deferred = 0
    for s in to_reschedule:
        dur = min(s.planned_minutes, 40 if budget < 90 else s.planned_minutes)
        if budget >= 20 and cursor + dur <= hard_cap_min:
            s.start_time = _to_hhmm(cursor)
            s.end_time = _to_hhmm(cursor + dur)
            s.planned_minutes = dur
            s.status = "rescheduled"
            cursor += dur + 10
            budget -= dur
            reorganized += 1
        else:
            s.status = "missed"
            s.difficulty_note = (s.difficulty_note + " | Deferred to protect sleep/burnout cap").strip(" |")
            deferred += 1

    db.commit()
    return {
        "reorganized_count": reorganized,
        "deferred_count": deferred,
        "message": f"Reorganized {reorganized} high-priority block(s) into remaining safe slots; deferred {deferred} to tomorrow to avoid burnout.",
        "sessions": sessions,
    }
