from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.agents.base import AgentContext, AgentResult, BaseAgent, timed_agent_call
from app.agents.specialized import (
    AITutorAgent,
    CurrentAffairsAgent,
    FitnessPETCoachAgent,
    PerformanceAnalyticsAgent,
    ReminderAccountabilityAgent,
    RevisionAgent,
    StudyPlannerAgent,
    SyllabusIntelligenceAgent,
)
from app.models.models import AgentRun, ChatMessage, UserProfile
from app.services.fitness_service import generate_weekly_fitness_plan
from app.services.planner_service import generate_daily_schedule, reorganize_remaining_day
from app.services.rag_service import rag_service


class ChiefOrchestratorAgent(BaseAgent):
    """Coordinates all 8 specialized UPSC CAPF AC agents via a structured StateGraph-style pipeline:
    classify_intent -> retrieve_rag -> dispatch_specialists -> approval_gate -> persist_audit
    """

    name = "ChiefOrchestratorAgent"
    role = "Mission Commander & Multi-Agent Coordinator"

    def __init__(self) -> None:
        self.syllabus_agent = SyllabusIntelligenceAgent()
        self.planner_agent = StudyPlannerAgent()
        self.reminder_agent = ReminderAccountabilityAgent()
        self.ca_agent = CurrentAffairsAgent()
        self.tutor_agent = AITutorAgent()
        self.fitness_agent = FitnessPETCoachAgent()
        self.revision_agent = RevisionAgent()
        self.analytics_agent = PerformanceAnalyticsAgent()

    def classify_intent(self, message: str) -> str:
        m = message.lower()
        if any(k in m for k in ["morning briefing", "daily briefing", "start my day"]):
            return "morning_briefing"
        if any(k in m for k in ["timetable", "schedule", "plan", "reorganiz", "missed session", "mvp", "busy day"]):
            return "planner"
        if any(k in m for k in ["run", "pet", "pst", "800m", "100m", "shot put", "long jump", "workout", "fitness"]):
            return "fitness"
        if any(k in m for k in ["current affairs", "news", "pib", "hindu", "daily mcq"]):
            return "current_affairs"
        if any(k in m for k in ["revis", "flashcard", "mistake", "forget", "spaced"]):
            return "revision"
        if any(k in m for k in ["syllabus", "coverage", "pending chapters", "weightage"]):
            return "syllabus"
        if any(k in m for k in ["eod", "accountability", "reminder", "daily report"]):
            return "accountability"
        if any(k in m for k in ["weekly report", "sunday", "analytics", "performance", "mock score"]):
            return "analytics"
        return "tutor"

    async def handle_chat(
        self, db: Session, user_id: int, profile: UserProfile, message: str, language: str | None = None
    ) -> dict[str, Any]:
        # Save user message
        db.add(ChatMessage(user_id=user_id, role="user", agent_name="User", content=message))
        db.commit()

        rag_hits = rag_service.retrieve(db, user_id, message, top_k=4)
        ctx = AgentContext(
            db=db,
            user_id=user_id,
            profile=profile,
            message=message,
            language=language or profile.preferred_language,
            rag_hits=rag_hits,
        )

        intent = self.classify_intent(message)
        if intent == "morning_briefing":
            result, latency = await self._run_morning_briefing(ctx)
        else:
            agent_map = {
                "planner": self.planner_agent,
                "fitness": self.fitness_agent,
                "current_affairs": self.ca_agent,
                "revision": self.revision_agent,
                "syllabus": self.syllabus_agent,
                "accountability": self.reminder_agent,
                "analytics": self.analytics_agent,
                "tutor": self.tutor_agent,
            }
            specialist = agent_map[intent]
            result, latency = await timed_agent_call(specialist, ctx, specialist.execute(ctx))

        run = specialist_log = self.log_run(
            db, user_id, intent=result.intent, input_summary=message, result=result, latency_ms=latency
        )

        db.add(
            ChatMessage(
                user_id=user_id,
                role="assistant",
                agent_name=result.agent_name,
                content=result.response_text,
                citations=result.citations,
            )
        )
        db.commit()

        return {
            "agent_name": result.agent_name,
            "intent": result.intent,
            "reply": result.response_text,
            "citations": result.citations,
            "tools_called": result.tools_called,
            "requires_approval": result.requires_approval,
            "agent_run_id": specialist_log.id,
            "proposed_action": result.proposed_action,
            "latency_ms": latency,
        }

    async def _run_morning_briefing(self, ctx: AgentContext) -> tuple[AgentResult, int]:
        import time

        t0 = time.perf_counter()
        ana_res = await self.analytics_agent.execute(ctx)
        rev_res = await self.revision_agent.execute(ctx)
        fit_res = await self.fitness_agent.execute(ctx)
        ca_res = await self.ca_agent.execute(ctx)

        combined = (
            f"## CAPF COMMANDER — Morning Briefing ({date.today().isoformat()})\n\n"
            f"{ana_res.response_text}\n\n"
            f"{rev_res.response_text}\n\n"
            f"{fit_res.response_text}\n\n"
            f"{ca_res.response_text}"
        )
        res = AgentResult(
            agent_name=self.name,
            intent="morning_briefing",
            response_text=combined,
            tools_called=[
                "PerformanceAnalyticsAgent",
                "RevisionAgent",
                "FitnessPETCoachAgent",
                "CurrentAffairsAgent",
            ],
        )
        return res, int((time.perf_counter() - t0) * 1000)

    def execute_approved_action(self, db: Session, user_id: int, profile: UserProfile, run_id: int, approve: bool) -> AgentRun | None:
        run = db.query(AgentRun).filter_by(id=run_id, user_id=user_id).first()
        if not run:
            return None
        run.approved = approve
        if not approve:
            run.status = "rejected"
            db.commit()
            db.refresh(run)
            return run

        action = (run.proposed_action or {}).get("action", "")
        if action == "reorganize_day":
            reorganize_remaining_day(db, user_id, profile)
        elif action == "generate_mvp":
            generate_daily_schedule(db, user_id, profile, minimum_viable=True, overwrite=True)
        elif action == "generate_daily_plan":
            generate_daily_schedule(db, user_id, profile, minimum_viable=False, overwrite=True)
        elif action == "generate_fitness_plan":
            generate_weekly_fitness_plan(db, user_id, profile, overwrite=True)

        run.status = "approved"
        db.commit()
        db.refresh(run)
        return run


orchestrator = ChiefOrchestratorAgent()
