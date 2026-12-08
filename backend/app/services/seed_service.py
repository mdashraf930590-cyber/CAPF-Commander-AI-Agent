from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.data.capf_syllabus_seed import (
    QUESTION_BANK_SEED,
    SYLLABUS_SEED,
    build_initial_current_affairs,
)
from app.models.models import (
    CurrentAffairsItem,
    DailyReport,
    FitnessPlanSession,
    Flashcard,
    MistakeEntry,
    MockTestAttempt,
    Paper2Submission,
    QuestionBankItem,
    Reminder,
    StudySession,
    SyllabusNode,
    User,
    UserProfile,
    UserSyllabusProgress,
    WorkoutLog,
)

ALL_PRIORITY_SUBJECTS = [
    "General Mental Ability",
    "General Science",
    "Indian Polity and Economy",
    "History of India",
    "Indian and World Geography",
    "Current Events",
    "Paper II (Essay & Language)",
]


def ensure_global_seed(db: Session) -> None:
    """Idempotently populate official UPSC CAPF AC syllabus and practice question bank."""
    existing_codes = {row[0] for row in db.query(SyllabusNode.code).all()}
    for idx, item in enumerate(SYLLABUS_SEED):
        if item["code"] not in existing_codes:
            db.add(SyllabusNode(order_index=idx + 1, **item))

    if db.query(QuestionBankItem).count() == 0:
        for q in QUESTION_BANK_SEED:
            db.add(
                QuestionBankItem(
                    paper="Paper I",
                    is_verified_pyq=False,
                    source_label="AI Practice (CAPF Pattern)",
                    **q,
                )
            )
    db.commit()


def ensure_user_syllabus_rows(db: Session, user_id: int) -> None:
    nodes = db.query(SyllabusNode).order_by(SyllabusNode.order_index).all()
    existing_node_ids = {
        row[0]
        for row in db.query(UserSyllabusProgress.node_id)
        .filter(UserSyllabusProgress.user_id == user_id)
        .all()
    }
    for node in nodes:
        if node.id not in existing_node_ids:
            db.add(
                UserSyllabusProgress(
                    user_id=user_id,
                    node_id=node.id,
                    status="not_started",
                    mastery_score=0.0,
                    hours_spent=0.0,
                    is_sample=False,
                )
            )
    db.commit()


def ensure_demo_user(db: Session) -> User:
    """Create or retrieve the pre-configured Demo Aspirant matching user's exact onboarding."""
    ensure_global_seed(db)
    demo_email = "commander@capf.local"
    user = db.query(User).filter(User.email == demo_email).first()
    if user:
        ensure_user_syllabus_rows(db, user.id)
        return user

    user = User(
        email=demo_email,
        full_name="Aspirant Commander",
        hashed_password=hash_password("Capf@2027"),
        is_demo_user=True,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        target_exam="UPSC CAPF AC 2027",
        exam_date=date(2027, 7, 4),
        notification_date=date(2027, 2, 17),
        daily_study_minutes=150,  # Working / College 2.5 hrs focused study
        daily_pt_minutes=40,      # 40 min progressive fitness
        availability_mode="working_college",
        wake_time="06:00",
        sleep_time="23:00",
        work_start="09:30",
        work_end="18:00",
        preferred_study_window="morning_and_evening",
        syllabus_level="beginner",
        weak_subjects=ALL_PRIORITY_SUBJECTS.copy(),
        pet_category="male",
        pst_region_category="general",
        fitness_baseline="beginner",
        preferred_language="english",
        essay_medium="english",
        llm_provider="gemini",
        llm_model="gemini-2.5-flash",
        ollama_base_url="http://localhost:11434",
        ollama_model="llama3.1",
        streak_days=3,
        longest_streak_days=3,
    )
    db.add(profile)
    db.flush()

    ensure_user_syllabus_rows(db, user.id)
    seed_sample_demo_records(db, user.id)
    db.commit()
    db.refresh(user)
    return user


def seed_sample_demo_records(db: Session, user_id: int) -> None:
    """Seed clearly labeled sample records (is_sample=True) for immediate exploration."""
    today = date.today()
    now = datetime.now(timezone.utc)

    # Mark 2 beginner starter chapters as sample progress (~8% of syllabus = beginner 0-15%)
    pol_node = db.query(SyllabusNode).filter(SyllabusNode.code == "P1-POL-01").first()
    gma_node = db.query(SyllabusNode).filter(SyllabusNode.code == "P1-GMA-01").first()
    sci_node = db.query(SyllabusNode).filter(SyllabusNode.code == "P1-SCI-01").first()

    if pol_node:
        prog = (
            db.query(UserSyllabusProgress)
            .filter_by(user_id=user_id, node_id=pol_node.id)
            .first()
        )
        if prog:
            prog.status = "needs_revision"
            prog.mastery_score = 68.0
            prog.hours_spent = 3.5
            prog.active_recall_passed = True
            prog.revision_stage = 1
            prog.next_revision_date = today
            prog.last_studied_at = now - timedelta(days=1)
            prog.is_sample = True

    if gma_node:
        prog = (
            db.query(UserSyllabusProgress)
            .filter_by(user_id=user_id, node_id=gma_node.id)
            .first()
        )
        if prog:
            prog.status = "in_progress"
            prog.mastery_score = 42.0
            prog.hours_spent = 2.0
            prog.last_studied_at = now - timedelta(days=1)
            prog.is_sample = True

    if sci_node:
        prog = (
            db.query(UserSyllabusProgress)
            .filter_by(user_id=user_id, node_id=sci_node.id)
            .first()
        )
        if prog:
            prog.status = "in_progress"
            prog.mastery_score = 35.0
            prog.hours_spent = 1.5
            prog.is_sample = True

    # Sample flashcards (due today so Revision works right away)
    sample_cards = [
        Flashcard(
            user_id=user_id,
            subject="Indian Polity and Economy",
            syllabus_node_id=pol_node.id if pol_node else None,
            front="Compare Writ Jurisdiction of Supreme Court (Art 32) vs High Court (Art 226).",
            back="Art 32: Only for Fundamental Rights, SC cannot refuse, narrower territorial/purpose scope. Art 226: Both FRs and ordinary legal rights ('any other purpose'), discretionary, wider scope.",
            hint="Think: Which article covers 'any other purpose'?",
            next_due=today,
            interval_days=1,
            is_sample=True,
        ),
        Flashcard(
            user_id=user_id,
            subject="Current Events",
            front="List the primary border-guarding mandates of BSF, ITBP, and SSB.",
            back="BSF: Indo-Pakistan & Indo-Bangladesh borders. ITBP: India-China (LAC). SSB: Indo-Nepal & Indo-Bhutan borders. All under MHA.",
            hint="Three forces, five international borders.",
            next_due=today,
            interval_days=1,
            is_sample=True,
        ),
        Flashcard(
            user_id=user_id,
            subject="General Science",
            syllabus_node_id=sci_node.id if sci_node else None,
            front="Why does Total Internal Reflection (TIR) require light to travel from denser to rarer medium?",
            back="Refracted ray bends away from the normal; beyond the critical angle, 100% of light reflects back into the denser medium (used in optical fibres).",
            hint="Angle of incidence > Critical angle.",
            next_due=today,
            interval_days=1,
            is_sample=True,
        ),
    ]
    db.add_all(sample_cards)

    # Sample mistake notebook entries
    db.add_all(
        [
            MistakeEntry(
                user_id=user_id,
                subject="Indian Polity and Economy",
                topic="Parliamentary Bills",
                question_text="Can a Joint Sitting be called for a Money Bill or Constitutional Amendment Bill?",
                user_answer="Yes, for Money Bills if Rajya Sabha delays 6 months",
                correct_answer="No — Joint Sitting (Art 108) applies ONLY to Ordinary Bills and Financial Bills (I & II).",
                concept_flaw="Confused Rajya Sabha's 14-day limit on Money Bills with the 6-month deadlock condition under Art 108.",
                lesson_learned="Art 108 excludes Money Bills (Art 110) and Constitutional Amendment Bills (Art 368).",
                source_type="sample_baseline",
                is_sample=True,
            ),
            MistakeEntry(
                user_id=user_id,
                subject="Indian and World Geography",
                topic="Ocean Currents",
                question_text="Is the Agulhas Current a warm or cold current?",
                user_answer="Cold current",
                correct_answer="Warm current flowing southward along the southeast coast of Africa.",
                concept_flaw="Mixed up Benguela (cold, West Africa) with Agulhas (warm, East Africa).",
                lesson_learned="West coasts in subtropics typically have cold currents (Benguela, Humboldt); East coasts have warm currents (Agulhas, Kuroshio).",
                source_type="sample_baseline",
                is_sample=True,
            ),
        ]
    )

    # Sample current affairs digest
    for ca in build_initial_current_affairs(today):
        db.add(CurrentAffairsItem(user_id=user_id, **ca))

    # Sample baseline workout log
    db.add(
        WorkoutLog(
            user_id=user_id,
            log_date=today - timedelta(days=1),
            workout_type="Base Jog + Mobility Warmup",
            duration_min=35,
            distance_km=2.0,
            pace_min_km=8.5,
            run_100m_sec=19.8,
            run_800m_sec=290.0,  # 4m 50s beginner baseline vs 3m 45s Male target
            long_jump_m=2.7,
            shot_put_m=3.4,
            pushups=12,
            plank_sec=40,
            rpe=6,
            soreness_note="Sample beginner baseline — building aerobic base safely.",
            is_sample=True,
        )
    )

    # Sample diagnostic mock attempt
    db.add(
        MockTestAttempt(
            user_id=user_id,
            test_title="Diagnostic Baseline Mini-Mock (Sample)",
            test_type="mini_mock",
            total_questions=10,
            attempted=9,
            unattempted=1,
            correct=5,
            wrong=4,
            raw_score=round(5 * 2.0 - 4 * (2.0 / 3.0), 2),
            max_score=20.0,
            negative_marks_lost=round(4 * (2.0 / 3.0), 2),
            accuracy_pct=55.6,
            duration_seconds=540,
            subject_breakdown={
                "Indian Polity and Economy": {"correct": 2, "wrong": 1, "accuracy": 66.7},
                "General Science": {"correct": 1, "wrong": 1, "accuracy": 50.0},
                "General Mental Ability": {"correct": 1, "wrong": 1, "accuracy": 50.0},
                "History of India": {"correct": 1, "wrong": 1, "accuracy": 50.0},
            },
            weak_topics=["General Science", "History of India", "Negative Marking Control"],
            is_sample=True,
        )
    )

    # Sample previous day report for trend display
    db.add(
        DailyReport(
            user_id=user_id,
            report_date=today - timedelta(days=1),
            accountability_score=78,
            planned_minutes=190,
            completed_minutes=150,
            tasks_planned=4,
            tasks_completed=3,
            topics_covered=["Fundamental Rights & Writs", "Base Jog 2.0 km"],
            pending_tasks=["Syllogisms Active Recall Set"],
            revisions_done=1,
            pt_completed=True,
            mentor_feedback="Sample Day Report: Solid consistency on a working schedule. Focus today on clearing the overdue Syllogisms slot and doing your Day-1 revision.",
            is_sample=True,
        )
    )


def clear_sample_data(db: Session, user_id: int) -> dict[str, int]:
    """Delete all is_sample=True rows for a user while preserving genuine user progress."""
    deleted: dict[str, int] = {}
    for model, key in [
        (StudySession, "study_sessions"),
        (Reminder, "reminders"),
        (FitnessPlanSession, "fitness_plans"),
        (WorkoutLog, "workout_logs"),
        (CurrentAffairsItem, "current_affairs"),
        (Flashcard, "flashcards"),
        (MistakeEntry, "mistakes"),
        (MockTestAttempt, "mock_tests"),
        (Paper2Submission, "paper2_submissions"),
        (DailyReport, "daily_reports"),
    ]:
        count = db.query(model).filter(model.user_id == user_id, model.is_sample.is_(True)).delete()
        deleted[key] = count

    # Reset sample syllabus progress flags
    progs = (
        db.query(UserSyllabusProgress)
        .filter(UserSyllabusProgress.user_id == user_id, UserSyllabusProgress.is_sample.is_(True))
        .all()
    )
    for p in progs:
        p.status = "not_started"
        p.mastery_score = 0.0
        p.hours_spent = 0.0
        p.active_recall_passed = False
        p.revision_stage = 0
        p.next_revision_date = None
        p.is_sample = False
    deleted["syllabus_progress_reset"] = len(progs)
    db.commit()
    return deleted
