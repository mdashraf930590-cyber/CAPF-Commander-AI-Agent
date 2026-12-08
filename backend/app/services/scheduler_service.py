import os
from datetime import date
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.models import StudySession, UserProfile
from app.services.analytics_service import generate_eod_report, generate_weekly_report
from app.services.current_affairs_service import refresh_daily_current_affairs
from app.services.notification_service import process_reminder_tick
from app.services.planner_service import generate_daily_schedule

scheduler = AsyncIOScheduler()


async def job_reminder_tick() -> None:
    db = SessionLocal()
    try:
        await process_reminder_tick(db)
    finally:
        db.close()


async def job_morning_autonomous_routine() -> None:
    """Every morning at 05:45: review yesterday, refresh current affairs, generate today's plan if absent."""
    db = SessionLocal()
    try:
        today = date.today()
        profiles = db.query(UserProfile).all()
        for prof in profiles:
            has_today = (
                db.query(StudySession)
                .filter(StudySession.user_id == prof.user_id, StudySession.session_date == today)
                .count()
                > 0
            )
            if not has_today:
                generate_daily_schedule(db, prof.user_id, prof, target_date=today, overwrite=False)
            await refresh_daily_current_affairs(db, prof.user_id, prof)
    finally:
        db.close()


async def job_eod_review() -> None:
    """Every evening at 21:30: compute daily accountability report and mentor feedback."""
    db = SessionLocal()
    try:
        for prof in db.query(UserProfile).all():
            generate_eod_report(db, prof.user_id, prof)
    finally:
        db.close()


async def job_weekly_sunday_review() -> None:
    """Every Sunday at 20:00: generate weekly performance + fitness report."""
    db = SessionLocal()
    try:
        for prof in db.query(UserProfile).all():
            generate_weekly_report(db, prof.user_id, prof)
    finally:
        db.close()


def start_scheduler() -> None:
    settings = get_settings()
    if os.environ.get("VERCEL") or not settings.enable_scheduler or scheduler.running:
        return
    scheduler.add_job(job_reminder_tick, IntervalTrigger(minutes=1), id="reminder_tick", replace_existing=True)
    scheduler.add_job(
        job_morning_autonomous_routine,
        CronTrigger(hour=5, minute=45),
        id="morning_autonomous_routine",
        replace_existing=True,
    )
    scheduler.add_job(
        job_eod_review,
        CronTrigger(hour=21, minute=30),
        id="eod_review",
        replace_existing=True,
    )
    scheduler.add_job(
        job_weekly_sunday_review,
        CronTrigger(day_of_week="sun", hour=20, minute=0),
        id="weekly_sunday_review",
        replace_existing=True,
    )
    scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
