from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.agents.orchestrator import orchestrator
from app.api.deps import get_current_profile, get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.data.capf_syllabus_seed import PAPER2_PROMPTS_SEED
from app.models.models import (
    AgentRun,
    ChatMessage,
    DailyReport,
    MockTestAttempt,
    Paper2Submission,
    QuestionBankItem,
    User,
    UserProfile,
    WeeklyReport,
)
from app.schemas.schemas import (
    AgentChatRequest,
    IntegrationTestRequest,
    Paper1SubmitIn,
    Paper2EvaluateIn,
)
from app.services.analytics_service import (
    generate_eod_report,
    generate_weekly_report,
    get_dashboard_overview,
)
from app.services.exam_service import evaluate_paper1_attempt, evaluate_paper2_submission
from app.services.llm_provider import llm_service
from app.services.notification_service import build_ics_calendar, test_integration_channel

router = APIRouter(tags=["exams-analytics-agents-integrations"])


# === EXAMS ===
@router.get("/api/exams/paper1/questions")
def get_paper1_questions(
    subject: str | None = None,
    limit: int = 15,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(QuestionBankItem)
    if subject and subject != "ALL":
        q = q.filter(QuestionBankItem.subject == subject)
    items = q.limit(min(125, max(5, limit))).all()
    return [
        {
            "id": item.id,
            "subject": item.subject,
            "topic": item.topic,
            "question_type": item.question_type,
            "question_text": item.question_text,
            "options": item.options,
            "difficulty": item.difficulty,
            "is_verified_pyq": item.is_verified_pyq,
            "source_label": item.source_label,
        }
        for item in items
    ]


@router.post("/api/exams/paper1/submit")
def submit_paper1(
    payload: Paper1SubmitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return evaluate_paper1_attempt(
        db,
        user.id,
        test_title=payload.test_title,
        test_type=payload.test_type,
        duration_seconds=payload.duration_seconds,
        answers=[a.model_dump() for a in payload.answers],
    )


@router.get("/api/exams/paper2/prompts")
def get_paper2_prompts(user: User = Depends(get_current_user)):
    return PAPER2_PROMPTS_SEED


@router.post("/api/exams/paper2/evaluate")
async def evaluate_paper2(
    payload: Paper2EvaluateIn,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    return await evaluate_paper2_submission(
        db,
        user.id,
        profile,
        task_type=payload.task_type,
        prompt=payload.prompt,
        source_passage=payload.source_passage,
        submission_text=payload.submission_text,
        target_word_limit=payload.target_word_limit,
    )


@router.get("/api/exams/history")
def exam_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    paper1 = (
        db.query(MockTestAttempt)
        .filter(MockTestAttempt.user_id == user.id)
        .order_by(MockTestAttempt.created_at.desc())
        .all()
    )
    paper2 = (
        db.query(Paper2Submission)
        .filter(Paper2Submission.user_id == user.id)
        .order_by(Paper2Submission.created_at.desc())
        .all()
    )
    return {"paper1_attempts": paper1, "paper2_submissions": paper2}


# === ANALYTICS ===
@router.get("/api/analytics/dashboard")
def dashboard_overview(
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    return get_dashboard_overview(db, user.id, profile)


@router.post("/api/analytics/eod-report")
def create_eod_report(
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    return generate_eod_report(db, user.id, profile)


@router.get("/api/analytics/eod-reports")
def list_eod_reports(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(DailyReport)
        .filter(DailyReport.user_id == user.id)
        .order_by(DailyReport.report_date.desc())
        .limit(14)
        .all()
    )


@router.post("/api/analytics/weekly-report")
def create_weekly_report(
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    return generate_weekly_report(db, user.id, profile)


@router.get("/api/analytics/weekly-reports")
def list_weekly_reports(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(WeeklyReport)
        .filter(WeeklyReport.user_id == user.id)
        .order_by(WeeklyReport.week_end.desc())
        .limit(8)
        .all()
    )


# === MULTI-AGENT CHAT & AUDIT ===
@router.post("/api/agents/chat")
async def agent_chat(
    payload: AgentChatRequest,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    return await orchestrator.handle_chat(db, user.id, profile, payload.message, payload.language)


@router.get("/api/agents/chat/history")
def agent_chat_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == user.id)
        .order_by(ChatMessage.created_at.asc())
        .limit(60)
        .all()
    )


@router.get("/api/agents/runs")
def list_agent_runs(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(AgentRun)
        .filter(AgentRun.user_id == user.id)
        .order_by(AgentRun.created_at.desc())
        .limit(30)
        .all()
    )


@router.post("/api/agents/runs/{run_id}/approve")
def approve_agent_run(
    run_id: int,
    approve: bool = True,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    run = orchestrator.execute_approved_action(db, user.id, profile, run_id, approve)
    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found")
    return run


# === INTEGRATIONS ===
@router.get("/api/integrations/status")
def integrations_status(
    profile: UserProfile = Depends(get_current_profile),
):
    settings = get_settings()
    channels = profile.notification_channels or {}
    keys = profile.api_keys or {}
    return {
        "llm": {
            "active_provider": profile.llm_provider,
            "active_model": profile.llm_model,
            "gemini_configured": bool(keys.get("gemini") or settings.gemini_api_key),
            "openai_configured": bool(keys.get("openai") or settings.openai_api_key),
            "anthropic_configured": bool(keys.get("anthropic") or settings.anthropic_api_key),
            "ollama_configured": bool(keys.get("ollama") or settings.ollama_api_key),
            "ollama_base_url": profile.ollama_base_url,
        },
        "notifications": {
            "in_app": bool(channels.get("in_app", True)),
            "browser_push": bool(channels.get("browser_push", True)),
            "smtp_ready": bool(settings.smtp_host and channels.get("email_to")),
            "telegram_ready": bool(settings.telegram_bot_token and (channels.get("telegram_chat_id") or settings.telegram_chat_id)),
            "google_calendar_oauth_ready": bool(settings.google_client_id and settings.google_client_secret),
            "ics_feed_available": True,
        },
    }


@router.post("/api/integrations/test")
async def test_integration(
    payload: IntegrationTestRequest,
    profile: UserProfile = Depends(get_current_profile),
):
    if payload.channel == "llm":
        return await llm_service.test_connection(profile)
    return await test_integration_channel(profile, payload.channel)


@router.get("/api/integrations/calendar.ics")
def download_ics_calendar(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ics = build_ics_calendar(db, user.id)
    return Response(
        content=ics,
        media_type="text/calendar",
        headers={"Content-Disposition": 'attachment; filename="capf-commander-schedule.ics"'},
    )
