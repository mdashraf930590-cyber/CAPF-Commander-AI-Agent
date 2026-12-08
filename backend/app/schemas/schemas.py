from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    email: str
    full_name: str
    is_demo_user: bool = False


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=6)
    full_name: str = Field(min_length=2)


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    is_demo_user: bool


class ProfileOut(BaseModel):
    target_exam: str
    exam_date: date
    notification_date: date
    daily_study_minutes: int
    daily_pt_minutes: int
    availability_mode: str
    wake_time: str
    sleep_time: str
    work_start: str
    work_end: str
    preferred_study_window: str
    syllabus_level: str
    weak_subjects: list[str]
    pet_category: str
    pst_region_category: str
    fitness_baseline: str
    preferred_language: str
    essay_medium: str
    llm_provider: str
    llm_model: str
    ollama_base_url: str
    ollama_model: str
    masked_api_keys: dict[str, str] = Field(default_factory=dict)
    srs_intervals_days: list[int]
    pomodoro_focus_min: int
    pomodoro_break_min: int
    require_human_approval: bool
    notification_channels: dict[str, Any]
    streak_days: int
    longest_streak_days: int


class ProfileUpdate(BaseModel):
    target_exam: str | None = None
    exam_date: date | None = None
    notification_date: date | None = None
    daily_study_minutes: int | None = Field(default=None, ge=30, le=720)
    daily_pt_minutes: int | None = Field(default=None, ge=15, le=180)
    availability_mode: str | None = None
    wake_time: str | None = None
    sleep_time: str | None = None
    work_start: str | None = None
    work_end: str | None = None
    preferred_study_window: str | None = None
    syllabus_level: str | None = None
    weak_subjects: list[str] | None = None
    pet_category: str | None = None
    pst_region_category: str | None = None
    fitness_baseline: str | None = None
    preferred_language: str | None = None
    essay_medium: str | None = None
    llm_provider: str | None = None
    llm_model: str | None = None
    ollama_base_url: str | None = None
    ollama_model: str | None = None
    api_keys: dict[str, str] | None = None
    srs_intervals_days: list[int] | None = None
    pomodoro_focus_min: int | None = Field(default=None, ge=15, le=90)
    pomodoro_break_min: int | None = Field(default=None, ge=3, le=30)
    require_human_approval: bool | None = None
    notification_channels: dict[str, Any] | None = None


class SyllabusNodeOut(BaseModel):
    id: int
    code: str
    paper: str
    subject: str
    topic: str
    subtopic: str
    chapter: str
    micro_objectives: list[str]
    recommended_sources: list[str]
    weightage_priority: int
    estimated_hours: float
    status: str
    mastery_score: float
    hours_spent: float
    active_recall_passed: bool
    revision_stage: int
    lapse_count: int
    next_revision_date: date | None
    notes: str
    is_sample: bool


class SyllabusProgressUpdate(BaseModel):
    status: str | None = None
    hours_spent_delta: float | None = Field(default=None, ge=0.0, le=24.0)
    active_recall_passed: bool | None = None
    mastery_score: float | None = Field(default=None, ge=0.0, le=100.0)
    notes: str | None = None


class StudySessionOut(BaseModel):
    id: int
    session_date: date
    start_time: str
    end_time: str
    planned_minutes: int
    actual_minutes: int
    title: str
    category: str
    subject: str
    syllabus_node_id: int | None
    objectives: list[str]
    technique: str
    status: str
    difficulty_note: str
    is_mvp: bool
    is_locked: bool
    is_sample: bool


class StudySessionUpdate(BaseModel):
    status: str | None = None
    actual_minutes: int | None = Field(default=None, ge=0, le=600)
    difficulty_note: str | None = None
    start_time: str | None = None
    end_time: str | None = None


class GeneratePlanRequest(BaseModel):
    target_date: date | None = None
    minimum_viable: bool = False
    overwrite: bool = True


class ReorganizePlanRequest(BaseModel):
    target_date: date | None = None
    missed_session_id: int | None = None
    available_minutes_remaining: int | None = None


class ReminderOut(BaseModel):
    id: int
    study_session_id: int | None
    reminder_type: str
    scheduled_for: datetime
    sent_at: datetime | None
    followup_count: int
    status: str
    channel: str
    title: str
    message: str
    user_response: dict[str, Any]
    is_sample: bool


class ReminderResponseIn(BaseModel):
    completed: bool
    actual_minutes: int = Field(default=0, ge=0, le=480)
    difficulty: str = ""
    snooze_minutes: int | None = None


class WorkoutLogCreate(BaseModel):
    log_date: date | None = None
    plan_session_id: int | None = None
    workout_type: str
    duration_min: int = Field(ge=5, le=240)
    distance_km: float = Field(default=0.0, ge=0.0, le=50.0)
    run_100m_sec: float | None = Field(default=None, ge=9.0, le=60.0)
    run_800m_sec: float | None = Field(default=None, ge=90.0, le=900.0)
    long_jump_m: float | None = Field(default=None, ge=0.5, le=9.0)
    shot_put_m: float | None = Field(default=None, ge=0.5, le=20.0)
    pushups: int = Field(default=0, ge=0, le=300)
    plank_sec: int = Field(default=0, ge=0, le=1800)
    rpe: int = Field(default=5, ge=1, le=10)
    soreness_note: str = ""


class TutorAskRequest(BaseModel):
    question: str = Field(min_length=2)
    subject: str | None = None
    language: str | None = None  # english | hinglish
    include_quiz: bool = False


class TutorQuizRequest(BaseModel):
    subject: str
    topic: str = ""
    count: int = Field(default=5, ge=1, le=15)
    question_type: str = "mixed"  # mcq | assertion_reason | mixed


class FlashcardCreate(BaseModel):
    subject: str
    front: str
    back: str
    hint: str = ""
    syllabus_node_id: int | None = None


class FlashcardReviewIn(BaseModel):
    flashcard_id: int
    quality: int = Field(ge=1, le=5)  # 1=forgot .. 5=mastered


class MistakeCreate(BaseModel):
    subject: str
    topic: str = ""
    question_text: str
    user_answer: str
    correct_answer: str
    concept_flaw: str
    lesson_learned: str


class Paper1AnswerItem(BaseModel):
    question_id: int
    selected_index: int | None = None


class Paper1SubmitIn(BaseModel):
    test_title: str = "Paper I Practice Mock"
    test_type: str = "mini_mock"
    duration_seconds: int = 0
    answers: list[Paper1AnswerItem]


class Paper2EvaluateIn(BaseModel):
    task_type: str = "essay"  # essay | precis | counter_argument | report | comprehension
    prompt: str
    source_passage: str = ""
    submission_text: str = Field(min_length=15)
    target_word_limit: int = 300


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1)
    language: str | None = None


class IntegrationTestRequest(BaseModel):
    channel: str  # llm | smtp | telegram | google_calendar
