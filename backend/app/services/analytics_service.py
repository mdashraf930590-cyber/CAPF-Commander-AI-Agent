from datetime import date, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.models.models import (
    CurrentAffairsItem,
    DailyReport,
    Flashcard,
    MistakeEntry,
    MockTestAttempt,
    Reminder,
    StudySession,
    SyllabusNode,
    UserProfile,
    UserSyllabusProgress,
    WeeklyReport,
    WorkoutLog,
)
from app.services.fitness_service import compute_fitness_summary


def compute_daily_accountability(db: Session, user_id: int, target_date: date | None = None) -> dict[str, Any]:
    day = target_date or date.today()
    sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == user_id, StudySession.session_date == day)
        .all()
    )
    planned_min = sum(s.planned_minutes for s in sessions)
    completed_sessions = [s for s in sessions if s.status == "completed"]
    completed_min = sum(s.actual_minutes or s.planned_minutes for s in completed_sessions)
    pt_done = any(s.category == "pt" and s.status == "completed" for s in sessions) or (
        db.query(WorkoutLog).filter(WorkoutLog.user_id == user_id, WorkoutLog.log_date == day).count() > 0
    )

    if not sessions:
        score = 65 if pt_done else 0
    else:
        task_ratio = len(completed_sessions) / len(sessions)
        time_ratio = min(1.0, completed_min / max(1, planned_min))
        pt_bonus = 15 if pt_done else 0
        score = min(100, round(task_ratio * 50 + time_ratio * 35 + pt_bonus))

    return {
        "date": day,
        "accountability_score": score,
        "planned_minutes": planned_min,
        "completed_minutes": completed_min,
        "tasks_planned": len(sessions),
        "tasks_completed": len(completed_sessions),
        "pt_completed": pt_done,
        "pending_tasks": [s.title for s in sessions if s.status in ("planned", "in_progress", "rescheduled")],
        "topics_covered": [s.title for s in completed_sessions],
    }


def generate_eod_report(db: Session, user_id: int, profile: UserProfile, target_date: date | None = None) -> DailyReport:
    day = target_date or date.today()
    stats = compute_daily_accountability(db, user_id, day)
    revs_done = (
        db.query(StudySession)
        .filter(
            StudySession.user_id == user_id,
            StudySession.session_date == day,
            StudySession.category == "revision",
            StudySession.status == "completed",
        )
        .count()
    )

    score = stats["accountability_score"]
    if score >= 85:
        feedback = "Outstanding officer-grade discipline today. Maintain hydration, sleep by target time, and keep the momentum into tomorrow's morning block."
    elif score >= 60:
        feedback = (
            f"Solid effort ({stats['completed_minutes']}/{stats['planned_minutes']} min). "
            f"Pending items ({len(stats['pending_tasks'])}) will be prioritized cleanly tomorrow morning without overloading you."
        )
    else:
        feedback = (
            "Tough schedule today—consistency beats perfection. Tomorrow, use the Minimum Viable Plan toggle if work gets heavy so your streak stays unbroken."
        )

    existing = (
        db.query(DailyReport)
        .filter(DailyReport.user_id == user_id, DailyReport.report_date == day)
        .first()
    )
    if existing:
        existing.accountability_score = score
        existing.planned_minutes = stats["planned_minutes"]
        existing.completed_minutes = stats["completed_minutes"]
        existing.tasks_planned = stats["tasks_planned"]
        existing.tasks_completed = stats["tasks_completed"]
        existing.topics_covered = stats["topics_covered"]
        existing.pending_tasks = stats["pending_tasks"]
        existing.revisions_done = revs_done
        existing.pt_completed = stats["pt_completed"]
        existing.mentor_feedback = feedback
        existing.is_sample = False
        report = existing
    else:
        report = DailyReport(
            user_id=user_id,
            report_date=day,
            accountability_score=score,
            planned_minutes=stats["planned_minutes"],
            completed_minutes=stats["completed_minutes"],
            tasks_planned=stats["tasks_planned"],
            tasks_completed=stats["tasks_completed"],
            topics_covered=stats["topics_covered"],
            pending_tasks=stats["pending_tasks"],
            revisions_done=revs_done,
            pt_completed=stats["pt_completed"],
            mentor_feedback=feedback,
            is_sample=False,
        )
        db.add(report)

    # Update streak if meaningful work done
    if score >= 50:
        profile.streak_days = max(1, profile.streak_days + (0 if existing else 1))
        profile.longest_streak_days = max(profile.longest_streak_days, profile.streak_days)

    db.commit()
    db.refresh(report)
    return report


def generate_weekly_report(db: Session, user_id: int, profile: UserProfile) -> WeeklyReport:
    today = date.today()
    week_start = today - timedelta(days=6)

    sessions = (
        db.query(StudySession)
        .filter(
            StudySession.user_id == user_id,
            StudySession.session_date >= week_start,
            StudySession.session_date <= today,
        )
        .all()
    )
    total_study_hours = round(
        sum(s.actual_minutes or s.planned_minutes for s in sessions if s.status == "completed") / 60.0,
        2,
    )
    daily_reports = (
        db.query(DailyReport)
        .filter(
            DailyReport.user_id == user_id,
            DailyReport.report_date >= week_start,
            DailyReport.report_date <= today,
        )
        .all()
    )
    avg_acc = (
        round(sum(r.accountability_score for r in daily_reports) / len(daily_reports), 1)
        if daily_reports
        else float(compute_daily_accountability(db, user_id, today)["accountability_score"])
    )

    # Subject-wise completion
    rows = (
        db.query(SyllabusNode, UserSyllabusProgress)
        .join(UserSyllabusProgress, UserSyllabusProgress.node_id == SyllabusNode.id)
        .filter(UserSyllabusProgress.user_id == user_id)
        .all()
    )
    subj_map: dict[str, dict[str, Any]] = {}
    for node, prog in rows:
        s = subj_map.setdefault(node.subject, {"total": 0, "completed": 0, "in_progress": 0, "avg_mastery": 0.0, "sum_m": 0.0})
        s["total"] += 1
        s["sum_m"] += prog.mastery_score
        if prog.status == "completed":
            s["completed"] += 1
        elif prog.status in ("in_progress", "needs_revision"):
            s["in_progress"] += 1

    weak_areas: list[str] = []
    for subj, data in subj_map.items():
        data["avg_mastery"] = round(data["sum_m"] / max(1, data["total"]), 1)
        data["completion_pct"] = round((data["completed"] / max(1, data["total"])) * 100.0, 1)
        del data["sum_m"]
        if data["avg_mastery"] < 35.0:
            weak_areas.append(subj)

    fitness = compute_fitness_summary(db, user_id, profile)
    recs = [
        f"Prioritize {weak_areas[0]} & {weak_areas[1]}" if len(weak_areas) >= 2 else "Maintain balanced subject rotation",
        "Keep Sunday evening reserved for 1 Paper II Essay + Précis under strict time limit.",
        f"PET target focus: 800m ({fitness['benchmarks']['targets_human']['800m']}) and 100m ({fitness['benchmarks']['targets_human']['100m']}).",
    ]
    narrative = (
        f"Weekly CAPF Commander Review ({week_start} to {today}): Logged {total_study_hours} hrs of confirmed study "
        f"with {avg_acc}% average accountability. Total distance logged: {fitness['total_distance_km']} km. "
        f"Top focus next week: {', '.join(weak_areas[:3]) or 'Full revision cycle'}."
    )

    report = WeeklyReport(
        user_id=user_id,
        week_start=week_start,
        week_end=today,
        total_study_hours=total_study_hours,
        avg_accountability=avg_acc,
        subject_progress=subj_map,
        weak_areas=weak_areas[:4],
        fitness_summary={
            "total_distance_km": fitness["total_distance_km"],
            "total_workout_minutes": fitness["total_workout_minutes"],
            "personal_bests": fitness["personal_bests"],
        },
        recommendations=recs,
        narrative_report=narrative,
        is_sample=False,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def get_dashboard_overview(db: Session, user_id: int, profile: UserProfile) -> dict[str, Any]:
    today = date.today()
    days_to_exam = (profile.exam_date - today).days
    days_to_notification = (profile.notification_date - today).days

    # Syllabus completion
    rows = (
        db.query(SyllabusNode, UserSyllabusProgress)
        .join(UserSyllabusProgress, UserSyllabusProgress.node_id == SyllabusNode.id)
        .filter(UserSyllabusProgress.user_id == user_id)
        .all()
    )
    total_nodes = len(rows)
    completed_nodes = sum(1 for _, p in rows if p.status == "completed")
    in_progress_nodes = sum(1 for _, p in rows if p.status in ("in_progress", "needs_revision"))
    syllabus_pct = round(((completed_nodes + 0.4 * in_progress_nodes) / max(1, total_nodes)) * 100.0, 1)

    subj_progress: dict[str, dict[str, Any]] = {}
    for node, prog in rows:
        entry = subj_progress.setdefault(
            node.subject,
            {"subject": node.subject, "total": 0, "completed": 0, "in_progress": 0, "needs_revision": 0, "mastery_sum": 0.0},
        )
        entry["total"] += 1
        entry["mastery_sum"] += prog.mastery_score
        if prog.status == "completed":
            entry["completed"] += 1
        elif prog.status == "in_progress":
            entry["in_progress"] += 1
        elif prog.status == "needs_revision":
            entry["needs_revision"] += 1

    subject_cards = []
    for s in subj_progress.values():
        pct = round(((s["completed"] + 0.4 * (s["in_progress"] + s["needs_revision"])) / max(1, s["total"])) * 100.0, 1)
        subject_cards.append(
            {
                "subject": s["subject"],
                "total": s["total"],
                "completed": s["completed"],
                "in_progress": s["in_progress"],
                "needs_revision": s["needs_revision"],
                "completion_pct": pct,
                "avg_mastery": round(s["mastery_sum"] / max(1, s["total"]), 1),
            }
        )

    today_sessions = (
        db.query(StudySession)
        .filter(StudySession.user_id == user_id, StudySession.session_date == today)
        .order_by(StudySession.start_time)
        .all()
    )
    acc = compute_daily_accountability(db, user_id, today)

    # Weekly study trend (last 7 days)
    trend = []
    for offset in range(6, -1, -1):
        dt = today - timedelta(days=offset)
        day_sessions = (
            db.query(StudySession)
            .filter(StudySession.user_id == user_id, StudySession.session_date == dt)
            .all()
        )
        mins = sum(s.actual_minutes or s.planned_minutes for s in day_sessions if s.status == "completed")
        planned = sum(s.planned_minutes for s in day_sessions)
        trend.append({"date": dt.isoformat(), "label": dt.strftime("%a"), "completed_min": mins, "planned_min": planned})

    due_flashcards = (
        db.query(Flashcard)
        .filter(Flashcard.user_id == user_id, Flashcard.next_due <= today)
        .count()
    )
    due_topics = (
        db.query(UserSyllabusProgress)
        .filter(
            UserSyllabusProgress.user_id == user_id,
            (
                (UserSyllabusProgress.next_revision_date.is_not(None))
                & (UserSyllabusProgress.next_revision_date <= today)
            )
            | (UserSyllabusProgress.status == "needs_revision"),
        )
        .count()
    )
    active_reminders = (
        db.query(Reminder)
        .filter(Reminder.user_id == user_id, Reminder.status.in_(["pending", "sent", "escalated"]))
        .order_by(Reminder.scheduled_for.asc())
        .limit(8)
        .all()
    )
    mocks = (
        db.query(MockTestAttempt)
        .filter(MockTestAttempt.user_id == user_id)
        .order_by(MockTestAttempt.created_at.desc())
        .limit(5)
        .all()
    )
    ca_count = (
        db.query(CurrentAffairsItem)
        .filter((CurrentAffairsItem.user_id == user_id) | (CurrentAffairsItem.user_id.is_(None)))
        .count()
    )
    mistakes_count = db.query(MistakeEntry).filter(MistakeEntry.user_id == user_id, MistakeEntry.resolved.is_(False)).count()
    fitness = compute_fitness_summary(db, user_id, profile)

    return {
        "exam_countdown": {
            "target_exam": profile.target_exam,
            "exam_date": profile.exam_date.isoformat(),
            "notification_date": profile.notification_date.isoformat(),
            "days_remaining": days_to_exam,
            "days_to_notification": days_to_notification,
        },
        "today_summary": acc,
        "streak_days": profile.streak_days,
        "longest_streak_days": profile.longest_streak_days,
        "syllabus_completion_pct": syllabus_pct,
        "syllabus_counts": {
            "total": total_nodes,
            "completed": completed_nodes,
            "in_progress": in_progress_nodes,
        },
        "subject_progress": subject_cards,
        "today_schedule": today_sessions,
        "revisions_due_today": due_flashcards + due_topics,
        "due_flashcards": due_flashcards,
        "due_topics": due_topics,
        "unresolved_mistakes": mistakes_count,
        "current_affairs_count": ca_count,
        "active_reminders": active_reminders,
        "recent_mocks": mocks,
        "weekly_trend": trend,
        "fitness_summary": {
            "personal_bests": fitness["personal_bests"],
            "benchmarks": fitness["benchmarks"],
            "total_distance_km": fitness["total_distance_km"],
            "events_clearing_target": fitness["events_clearing_target"],
        },
        "has_sample_data": any(m.is_sample for m in mocks) or any(l.is_sample for l in fitness["logs"]),
    }
