from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_demo_user: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    profile: Mapped["UserProfile"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)

    target_exam: Mapped[str] = mapped_column(String(120), default="UPSC CAPF AC 2027")
    exam_date: Mapped[date] = mapped_column(Date, default=date(2027, 7, 4))
    notification_date: Mapped[date] = mapped_column(Date, default=date(2027, 2, 17))
    daily_study_minutes: Mapped[int] = mapped_column(Integer, default=150)  # 2.5 hrs study
    daily_pt_minutes: Mapped[int] = mapped_column(Integer, default=40)      # ~40 min PT
    availability_mode: Mapped[str] = mapped_column(String(60), default="working_college")

    wake_time: Mapped[str] = mapped_column(String(10), default="06:00")
    sleep_time: Mapped[str] = mapped_column(String(10), default="23:00")
    work_start: Mapped[str] = mapped_column(String(10), default="09:30")
    work_end: Mapped[str] = mapped_column(String(10), default="18:00")
    preferred_study_window: Mapped[str] = mapped_column(String(30), default="morning_and_evening")

    syllabus_level: Mapped[str] = mapped_column(String(40), default="beginner")
    weak_subjects: Mapped[list[str]] = mapped_column(JSON, default=list)

    pet_category: Mapped[str] = mapped_column(String(20), default="male")  # male | female
    pst_region_category: Mapped[str] = mapped_column(String(40), default="general")
    fitness_baseline: Mapped[str] = mapped_column(String(40), default="beginner")

    preferred_language: Mapped[str] = mapped_column(String(30), default="english")  # english | hinglish
    essay_medium: Mapped[str] = mapped_column(String(20), default="english")  # english | hindi

    llm_provider: Mapped[str] = mapped_column(String(30), default="gemini")  # gemini|openai|anthropic|ollama|offline
    llm_model: Mapped[str] = mapped_column(String(80), default="gemini-2.5-flash")
    ollama_base_url: Mapped[str] = mapped_column(String(255), default="http://localhost:11434")
    ollama_model: Mapped[str] = mapped_column(String(80), default="llama3.1")
    api_keys: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)

    srs_intervals_days: Mapped[list[int]] = mapped_column(JSON, default=lambda: [1, 3, 7, 15, 30])
    pomodoro_focus_min: Mapped[int] = mapped_column(Integer, default=25)
    pomodoro_break_min: Mapped[int] = mapped_column(Integer, default=5)
    require_human_approval: Mapped[bool] = mapped_column(Boolean, default=True)

    notification_channels: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=lambda: {
            "in_app": True,
            "browser_push": True,
            "email_enabled": False,
            "email_to": "",
            "telegram_enabled": False,
            "telegram_chat_id": "",
            "google_calendar_connected": False,
        },
    )

    streak_days: Mapped[int] = mapped_column(Integer, default=0)
    longest_streak_days: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship(back_populates="profile")


class SyllabusNode(Base):
    __tablename__ = "syllabus_nodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    paper: Mapped[str] = mapped_column(String(40), index=True)     # Paper I | Paper II | Stage II | Stage III
    subject: Mapped[str] = mapped_column(String(100), index=True)
    topic: Mapped[str] = mapped_column(String(150), index=True)
    subtopic: Mapped[str] = mapped_column(String(150))
    chapter: Mapped[str] = mapped_column(String(200))
    micro_objectives: Mapped[list[str]] = mapped_column(JSON, default=list)
    recommended_sources: Mapped[list[str]] = mapped_column(JSON, default=list)
    weightage_priority: Mapped[int] = mapped_column(Integer, default=3)  # 1 (low) to 5 (critical)
    estimated_hours: Mapped[float] = mapped_column(Float, default=3.0)
    order_index: Mapped[int] = mapped_column(Integer, default=0)


class UserSyllabusProgress(Base):
    __tablename__ = "user_syllabus_progress"
    __table_args__ = (UniqueConstraint("user_id", "node_id", name="uq_user_syllabus_node"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("syllabus_nodes.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(
        String(30), default="not_started"
    )  # not_started | in_progress | completed | needs_revision
    mastery_score: Mapped[float] = mapped_column(Float, default=0.0)
    hours_spent: Mapped[float] = mapped_column(Float, default=0.0)
    active_recall_passed: Mapped[bool] = mapped_column(Boolean, default=False)
    revision_stage: Mapped[int] = mapped_column(Integer, default=0)
    lapse_count: Mapped[int] = mapped_column(Integer, default=0)
    next_revision_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_studied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)

    node: Mapped["SyllabusNode"] = relationship()


class StudySession(Base):
    __tablename__ = "study_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_date: Mapped[date] = mapped_column(Date, index=True)
    start_time: Mapped[str] = mapped_column(String(10))  # HH:MM
    end_time: Mapped[str] = mapped_column(String(10))    # HH:MM
    planned_minutes: Mapped[int] = mapped_column(Integer, default=45)
    actual_minutes: Mapped[int] = mapped_column(Integer, default=0)

    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(30), default="study")
    # study | revision | current_affairs | pt | mock | break | routine
    subject: Mapped[str] = mapped_column(String(100), default="General")
    syllabus_node_id: Mapped[int | None] = mapped_column(
        ForeignKey("syllabus_nodes.id", ondelete="SET NULL"), nullable=True
    )
    objectives: Mapped[list[str]] = mapped_column(JSON, default=list)
    technique: Mapped[str] = mapped_column(String(60), default="Pomodoro + Active Recall")
    status: Mapped[str] = mapped_column(String(30), default="planned")
    # planned | in_progress | completed | missed | rescheduled
    difficulty_note: Mapped[str] = mapped_column(Text, default="")
    is_mvp: Mapped[bool] = mapped_column(Boolean, default=False)
    is_locked: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    study_session_id: Mapped[int | None] = mapped_column(
        ForeignKey("study_sessions.id", ondelete="CASCADE"), nullable=True
    )
    reminder_type: Mapped[str] = mapped_column(String(30), default="pre")
    # pre | start | overdue | completion | eod | weekly | custom
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_nudge_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    followup_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    # pending | sent | acknowledged | snoozed | resolved | escalated
    channel: Mapped[str] = mapped_column(String(30), default="in_app")
    title: Mapped[str] = mapped_column(String(200))
    message: Mapped[str] = mapped_column(Text)
    user_response: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)


class FitnessPlanSession(Base):
    __tablename__ = "fitness_plan_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    plan_date: Mapped[date] = mapped_column(Date, index=True)
    week_number: Mapped[int] = mapped_column(Integer, default=1)
    phase: Mapped[str] = mapped_column(String(80), default="Phase 1: Aerobic Base & Mobility")
    workout_type: Mapped[str] = mapped_column(String(80))
    focus_event: Mapped[str] = mapped_column(String(80), default="800m & Stamina")
    warmup: Mapped[str] = mapped_column(Text)
    main_workout: Mapped[str] = mapped_column(Text)
    cooldown: Mapped[str] = mapped_column(Text)
    target_duration_min: Mapped[int] = mapped_column(Integer, default=40)
    target_distance_km: Mapped[float] = mapped_column(Float, default=0.0)
    intensity_level: Mapped[str] = mapped_column(String(30), default="moderate")
    safety_note: Mapped[str] = mapped_column(Text, default="")
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)


class WorkoutLog(Base):
    __tablename__ = "workout_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    log_date: Mapped[date] = mapped_column(Date, index=True)
    plan_session_id: Mapped[int | None] = mapped_column(
        ForeignKey("fitness_plan_sessions.id", ondelete="SET NULL"), nullable=True
    )
    workout_type: Mapped[str] = mapped_column(String(80))
    duration_min: Mapped[int] = mapped_column(Integer, default=30)
    distance_km: Mapped[float] = mapped_column(Float, default=0.0)
    pace_min_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    run_100m_sec: Mapped[float | None] = mapped_column(Float, nullable=True)
    run_800m_sec: Mapped[float | None] = mapped_column(Float, nullable=True)
    long_jump_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    shot_put_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    pushups: Mapped[int] = mapped_column(Integer, default=0)
    plank_sec: Mapped[int] = mapped_column(Integer, default=0)
    rpe: Mapped[int] = mapped_column(Integer, default=5)  # 1-10 perceived exertion
    soreness_note: Mapped[str] = mapped_column(Text, default="")
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CurrentAffairsItem(Base):
    __tablename__ = "current_affairs_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    published_date: Mapped[date] = mapped_column(Date, index=True)
    title: Mapped[str] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(String(120))
    source_url: Mapped[str] = mapped_column(String(500), default="")
    category: Mapped[str] = mapped_column(String(80), index=True)
    summary: Mapped[str] = mapped_column(Text)
    why_capf: Mapped[str] = mapped_column(Text)
    static_link: Mapped[str] = mapped_column(String(200))
    paper2_angle: Mapped[str] = mapped_column(Text, default="")
    mcqs: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    is_live_fetched: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Flashcard(Base):
    __tablename__ = "flashcards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    subject: Mapped[str] = mapped_column(String(100), index=True)
    syllabus_node_id: Mapped[int | None] = mapped_column(
        ForeignKey("syllabus_nodes.id", ondelete="SET NULL"), nullable=True
    )
    front: Mapped[str] = mapped_column(Text)
    back: Mapped[str] = mapped_column(Text)
    hint: Mapped[str] = mapped_column(String(255), default="")
    next_due: Mapped[date] = mapped_column(Date, default=date.today, index=True)
    interval_days: Mapped[int] = mapped_column(Integer, default=1)
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)
    lapse_count: Mapped[int] = mapped_column(Integer, default=0)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)


class MistakeEntry(Base):
    __tablename__ = "mistake_notebook"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    subject: Mapped[str] = mapped_column(String(100), index=True)
    topic: Mapped[str] = mapped_column(String(150), default="")
    question_text: Mapped[str] = mapped_column(Text)
    user_answer: Mapped[str] = mapped_column(String(255))
    correct_answer: Mapped[str] = mapped_column(String(255))
    concept_flaw: Mapped[str] = mapped_column(Text)
    lesson_learned: Mapped[str] = mapped_column(Text)
    source_type: Mapped[str] = mapped_column(String(50), default="mock_test")
    reviewed_count: Mapped[int] = mapped_column(Integer, default=0)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class QuestionBankItem(Base):
    __tablename__ = "question_bank"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    paper: Mapped[str] = mapped_column(String(30), default="Paper I")
    subject: Mapped[str] = mapped_column(String(100), index=True)
    topic: Mapped[str] = mapped_column(String(150), default="")
    question_type: Mapped[str] = mapped_column(String(40), default="mcq")  # mcq | assertion_reason
    question_text: Mapped[str] = mapped_column(Text)
    options: Mapped[list[str]] = mapped_column(JSON)
    correct_index: Mapped[int] = mapped_column(Integer)
    explanation: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium")
    is_verified_pyq: Mapped[bool] = mapped_column(Boolean, default=False)
    pyq_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_label: Mapped[str] = mapped_column(String(100), default="AI Practice (CAPF Pattern)")


class MockTestAttempt(Base):
    __tablename__ = "mock_test_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    test_title: Mapped[str] = mapped_column(String(200))
    test_type: Mapped[str] = mapped_column(String(40), default="mini_mock")
    # mini_mock | sectional | full_paper1 | daily_ca
    total_questions: Mapped[int] = mapped_column(Integer)
    attempted: Mapped[int] = mapped_column(Integer)
    unattempted: Mapped[int] = mapped_column(Integer)
    correct: Mapped[int] = mapped_column(Integer)
    wrong: Mapped[int] = mapped_column(Integer)
    raw_score: Mapped[float] = mapped_column(Float)
    max_score: Mapped[float] = mapped_column(Float)
    negative_marks_lost: Mapped[float] = mapped_column(Float, default=0.0)
    accuracy_pct: Mapped[float] = mapped_column(Float)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    subject_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    weak_topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Paper2Submission(Base):
    __tablename__ = "paper2_submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    task_type: Mapped[str] = mapped_column(String(40))
    # essay | precis | counter_argument | report | comprehension | grammar
    prompt: Mapped[str] = mapped_column(Text)
    source_passage: Mapped[str] = mapped_column(Text, default="")
    submission_text: Mapped[str] = mapped_column(Text)
    word_count: Mapped[int] = mapped_column(Integer, default=0)
    target_word_limit: Mapped[int] = mapped_column(Integer, default=300)
    rubric_scores: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    max_score: Mapped[float] = mapped_column(Float, default=20.0)
    feedback: Mapped[str] = mapped_column(Text, default="")
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DailyReport(Base):
    __tablename__ = "daily_reports"
    __table_args__ = (UniqueConstraint("user_id", "report_date", name="uq_user_daily_report"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    report_date: Mapped[date] = mapped_column(Date, index=True)
    accountability_score: Mapped[int] = mapped_column(Integer, default=0)
    planned_minutes: Mapped[int] = mapped_column(Integer, default=0)
    completed_minutes: Mapped[int] = mapped_column(Integer, default=0)
    tasks_planned: Mapped[int] = mapped_column(Integer, default=0)
    tasks_completed: Mapped[int] = mapped_column(Integer, default=0)
    topics_covered: Mapped[list[str]] = mapped_column(JSON, default=list)
    pending_tasks: Mapped[list[str]] = mapped_column(JSON, default=list)
    revisions_done: Mapped[int] = mapped_column(Integer, default=0)
    pt_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    mentor_feedback: Mapped[str] = mapped_column(Text, default="")
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    week_start: Mapped[date] = mapped_column(Date, index=True)
    week_end: Mapped[date] = mapped_column(Date)
    total_study_hours: Mapped[float] = mapped_column(Float, default=0.0)
    avg_accountability: Mapped[float] = mapped_column(Float, default=0.0)
    subject_progress: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    weak_areas: Mapped[list[str]] = mapped_column(JSON, default=list)
    fitness_summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    recommendations: Mapped[list[str]] = mapped_column(JSON, default=list)
    narrative_report: Mapped[str] = mapped_column(Text, default="")
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    agent_name: Mapped[str] = mapped_column(String(80), index=True)
    intent: Mapped[str] = mapped_column(String(120))
    input_summary: Mapped[str] = mapped_column(Text)
    output_summary: Mapped[str] = mapped_column(Text)
    tools_called: Mapped[list[str]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(30), default="completed")
    # completed | pending_approval | approved | rejected | failed
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False)
    approved: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    proposed_action: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(20))  # user | assistant
    agent_name: Mapped[str] = mapped_column(String(80), default="ChiefOrchestratorAgent")
    content: Mapped[str] = mapped_column(Text)
    citations: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
