import json
from datetime import date
from typing import Any

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.models.models import QuestionBankItem, SyllabusNode, UserSyllabusProgress
from app.services.analytics_service import (
    compute_daily_accountability,
    generate_eod_report,
    generate_weekly_report,
    get_dashboard_overview,
)
from app.services.current_affairs_service import get_daily_mcq_challenge, refresh_daily_current_affairs
from app.services.fitness_service import compute_fitness_summary, generate_weekly_fitness_plan
from app.services.llm_provider import llm_service
from app.services.planner_service import generate_daily_schedule, reorganize_remaining_day
from app.services.rag_service import rag_service
from app.services.revision_service import get_due_revisions


class SyllabusIntelligenceAgent(BaseAgent):
    name = "SyllabusIntelligenceAgent"
    role = "UPSC CAPF AC Syllabus & Mastery Strategist"

    async def execute(self, ctx: AgentContext) -> AgentResult:
        rows = (
            ctx.db.query(SyllabusNode, UserSyllabusProgress)
            .join(UserSyllabusProgress, UserSyllabusProgress.node_id == SyllabusNode.id)
            .filter(UserSyllabusProgress.user_id == ctx.user_id)
            .all()
        )
        total = len(rows)
        completed = sum(1 for _, p in rows if p.status == "completed")
        needs_rev = [n.chapter for n, p in rows if p.status == "needs_revision"]
        not_started_high = [
            f"{n.subject}: {n.chapter}"
            for n, p in rows
            if p.status == "not_started" and n.weightage_priority >= 5
        ][:5]

        days_left = (ctx.profile.exam_date - date.today()).days
        summary = (
            f"### Official CAPF AC Syllabus Status ({days_left} days to {ctx.profile.exam_date})\n"
            f"- **Completed Chapters:** {completed}/{total}\n"
            f"- **Needs Revision:** {', '.join(needs_rev) if needs_rev else 'None flagged yet'}\n"
            f"- **Top Weightage Chapters Pending:**\n"
            + "\n".join(f"  - {c}" for c in not_started_high)
            + "\n\n*Rule enforced:* Chapters require an active recall pass before advancing to Mastered."
        )
        return AgentResult(
            agent_name=self.name,
            intent="syllabus_audit",
            response_text=summary,
            tools_called=["query_syllabus_tree", "priority_ranker"],
        )


class StudyPlannerAgent(BaseAgent):
    name = "StudyPlannerAgent"
    role = "Adaptive Daily Routine & Burnout-Safe Scheduler"

    async def execute(self, ctx: AgentContext) -> AgentResult:
        lower = ctx.message.lower()
        is_reorg = any(k in lower for k in ["miss", "reorganiz", "reschedul", "late", "skipped"])
        is_mvp = any(k in lower for k in ["busy", "minimum", "mvp", "tired", "less time"])

        if ctx.profile.require_human_approval and ("approve" not in lower) and ("generate" in lower or is_reorg):
            action_kind = "reorganize_day" if is_reorg else ("generate_mvp" if is_mvp else "generate_daily_plan")
            return AgentResult(
                agent_name=self.name,
                intent="plan_proposal",
                response_text=(
                    f"I have prepared a **{action_kind.replace('_', ' ').title()}** update calibrated to your "
                    f"{ctx.profile.daily_study_minutes} min study + {ctx.profile.daily_pt_minutes} min PT budget.\n"
                    f"Click **Approve Action** below to apply it to today's timetable."
                ),
                tools_called=["check_daily_capacity", "propose_schedule"],
                requires_approval=True,
                proposed_action={"action": action_kind, "date": date.today().isoformat()},
            )

        if is_reorg:
            out = reorganize_remaining_day(ctx.db, ctx.user_id, ctx.profile)
            return AgentResult(
                agent_name=self.name,
                intent="reorganize_day",
                response_text=out["message"],
                tools_called=["reorganize_remaining_day"],
            )

        sessions = generate_daily_schedule(
            ctx.db, ctx.user_id, ctx.profile, minimum_viable=is_mvp, overwrite=True
        )
        lines = [f"- `{s.start_time}-{s.end_time}` **{s.title}** ({s.technique})" for s in sessions]
        return AgentResult(
            agent_name=self.name,
            intent="generate_schedule",
            response_text="Generated today's burnout-safe CAPF timetable:\n" + "\n".join(lines),
            tools_called=["generate_daily_schedule", "sync_session_reminders"],
        )


class ReminderAccountabilityAgent(BaseAgent):
    name = "ReminderAccountabilityAgent"
    role = "Proactive Accountability & EOD Mentor"

    async def execute(self, ctx: AgentContext) -> AgentResult:
        stats = compute_daily_accountability(ctx.db, ctx.user_id)
        if "eod" in ctx.message.lower() or "report" in ctx.message.lower():
            report = generate_eod_report(ctx.db, ctx.user_id, ctx.profile)
            return AgentResult(
                agent_name=self.name,
                intent="eod_report",
                response_text=(
                    f"### End-of-Day Accountability Report ({report.report_date})\n"
                    f"- **Accountability Score:** {report.accountability_score}/100\n"
                    f"- **Study Completed:** {report.completed_minutes}/{report.planned_minutes} min "
                    f"({report.tasks_completed}/{report.tasks_planned} tasks)\n"
                    f"- **PT Completed:** {'Yes' if report.pt_completed else 'Pending'}\n"
                    f"- **Mentor Feedback:** {report.mentor_feedback}"
                ),
                tools_called=["compute_daily_accountability", "generate_eod_report"],
            )

        return AgentResult(
            agent_name=self.name,
            intent="accountability_check",
            response_text=(
                f"Today's live accountability score is **{stats['accountability_score']}/100** "
                f"({stats['tasks_completed']}/{stats['tasks_planned']} tasks confirmed, "
                f"{stats['completed_minutes']}/{stats['planned_minutes']} min). "
                f"Pending: {', '.join(stats['pending_tasks']) or 'All clear!'}"
            ),
            tools_called=["compute_daily_accountability"],
        )


class CurrentAffairsAgent(BaseAgent):
    name = "CurrentAffairsAgent"
    role = "CAPF Current Affairs & Security Researcher"

    async def execute(self, ctx: AgentContext) -> AgentResult:
        if "refresh" in ctx.message.lower() or "fetch" in ctx.message.lower():
            res = await refresh_daily_current_affairs(ctx.db, ctx.user_id, ctx.profile)
            mcqs = get_daily_mcq_challenge(ctx.db, ctx.user_id, limit=10)
            return AgentResult(
                agent_name=self.name,
                intent="refresh_current_affairs",
                response_text=f"{res['message']} Daily challenge now has **{len(mcqs)}** exam-oriented MCQs ready.",
                tools_called=["fetch_rss_feeds", "generate_ca_mcqs"],
            )

        mcqs = get_daily_mcq_challenge(ctx.db, ctx.user_id, limit=5)
        topics = "\n".join(f"- **{m['category']}**: {m['title']}" for m in mcqs[:4])
        return AgentResult(
            agent_name=self.name,
            intent="current_affairs_briefing",
            response_text=f"### Today's CAPF Current Affairs Highlights\n{topics}\n\nOpen the **Current Affairs** tab to take today's 10-15 MCQ challenge.",
            tools_called=["get_daily_mcq_challenge"],
        )


class AITutorAgent(BaseAgent):
    name = "AITutorAgent"
    role = "Experienced UPSC Faculty & Doubt Solver"

    async def execute(self, ctx: AgentContext) -> AgentResult:
        lang = ctx.language or ctx.profile.preferred_language or "english"
        rag_hits = ctx.rag_hits or rag_service.retrieve(ctx.db, ctx.user_id, ctx.message, top_k=4)

        context_block = "\n".join(
            f"[{h['source_type']}] {h['title']}: {h['snippet']}" for h in rag_hits
        )
        lang_instruction = (
            "Explain in clear, friendly Hinglish (easy Hindi-English mix for concepts, keeping official UPSC terminology in English)."
            if lang == "hinglish"
            else "Explain in crisp, simple English like a senior UPSC faculty mentor."
        )

        fallback = self._build_offline_faculty_answer(ctx.message, rag_hits, lang)

        system_prompt = (
            f"You are CAPF COMMANDER's Senior UPSC CAPF AC Faculty Mentor. {lang_instruction} "
            f"Always structure explanations with: (1) Core Concept, (2) Comparison Table or Timeline if relevant, "
            f"(3) CAPF Paper I/II Exam Angle, and (4) 1 Quick Active-Recall Check Question. "
            f"STRICT RULE: Never invent or claim any question appeared in a past UPSC exam unless verified."
        )
        prompt = f"Grounded Context:\n{context_block}\n\nStudent Question: {ctx.message}"
        llm_res = await llm_service.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            profile=ctx.profile,
            fallback_text=fallback,
        )

        citations = [{"title": h["title"], "source_type": h["source_type"]} for h in rag_hits]
        return AgentResult(
            agent_name=self.name,
            intent="doubt_solving",
            response_text=llm_res.text,
            tools_called=["rag_retrieve", f"llm:{llm_res.provider}"],
            citations=citations,
            metadata={"provider": llm_res.provider, "used_fallback": llm_res.used_fallback},
        )

    def _build_offline_faculty_answer(
        self, query: str, rag_hits: list[dict[str, Any]], lang: str
    ) -> str:
        top_hit = rag_hits[0] if rag_hits else None
        hinglish_note = (
            "\n*(Hinglish Mode Active — simple mix of Hindi & English)*\n"
            if lang == "hinglish"
            else ""
        )
        if top_hit:
            return (
                f"### UPSC CAPF Faculty Concept Breakdown{hinglish_note}\n"
                f"**Matched Reference:** {top_hit['title']} (*{top_hit['source_type']}*)\n\n"
                f"**Key Concept & Objectives:**\n{top_hit['snippet']}\n\n"
                f"**CAPF Exam Strategy:**\n"
                f"- **Paper I:** Focus on definitions, constitutional articles/chronology, and exception cases (UPSC loves 'which of the following is NOT correct').\n"
                f"- **Paper II:** Connect this concept to national security, governance, or constitutional balance in 2-3 crisp lines.\n\n"
                f"**Active Recall Check:** Summarize the 2 biggest differences or applications of '{top_hit['title']}' in your own words before moving on.\n\n"
                f"*Tip: Connect a Gemini API key or start local Ollama in Settings for deep generative Q&A on any arbitrary topic.*"
            )
        return (
            f"### UPSC CAPF Faculty Guidance{hinglish_note}\n"
            f"For your query **'{query}'**, break it down into:\n"
            f"1. **Definition & Core Principle** (NCERT level clarity)\n"
            f"2. **Indian Context & Constitutional/Policy Link**\n"
            f"3. **CAPF Paper I Trap Points** (exceptions, dates, committees)\n\n"
            f"*Connect Gemini or Ollama in Settings for full generative tutoring.*"
        )

    async def generate_topic_quiz(
        self, ctx: AgentContext, subject: str, topic: str, count: int = 5
    ) -> list[dict[str, Any]]:
        q_rows = (
            ctx.db.query(QuestionBankItem)
            .filter(QuestionBankItem.subject.ilike(f"%{subject}%"))
            .limit(count)
            .all()
        )
        if q_rows and ctx.profile.llm_provider == "offline":
            return [
                {
                    "id": q.id,
                    "question": q.question_text,
                    "options": q.options,
                    "correct_index": q.correct_index,
                    "explanation": q.explanation,
                    "source_label": q.source_label,
                }
                for q in q_rows
            ]

        if ctx.profile.llm_provider != "offline":
            prompt = (
                f"Generate {count} UPSC CAPF AC Paper I pattern MCQs (including at least 1 Assertion-Reason if count>=3) "
                f"for Subject: {subject}, Topic: {topic or 'Core Concepts'}. "
                f"Output STRICT JSON array with keys: question, options (4 strings), correct_index (0-3), explanation. "
                f"Do NOT claim any question is a UPSC PYQ."
            )
            res = await llm_service.generate(
                prompt=prompt,
                system_prompt="You are a UPSC CAPF AC test designer. Output valid JSON array only.",
                profile=ctx.profile,
                fallback_text="",
            )
            if not res.used_fallback:
                try:
                    raw = res.text.strip()
                    if "```" in raw:
                        raw = raw.split("```")[1].lstrip("json").strip()
                    parsed = json.loads(raw)
                    if isinstance(parsed, list) and parsed:
                        for idx, item in enumerate(parsed):
                            item.setdefault("id", idx + 1)
                            item["source_label"] = "AI Practice (CAPF Pattern)"
                        return parsed[:count]
                except Exception:
                    pass

        return [
            {
                "id": q.id,
                "question": q.question_text,
                "options": q.options,
                "correct_index": q.correct_index,
                "explanation": q.explanation,
                "source_label": q.source_label,
            }
            for q in q_rows
        ]


class FitnessPETCoachAgent(BaseAgent):
    name = "FitnessPETCoachAgent"
    role = "CAPF PET Strength, Endurance & Injury-Safe Coach"

    async def execute(self, ctx: AgentContext) -> AgentResult:
        summary = compute_fitness_summary(ctx.db, ctx.user_id, ctx.profile)
        targets = summary["benchmarks"]["targets_human"]
        pbs = summary["personal_bests"]
        if "generate" in ctx.message.lower() or "plan" in ctx.message.lower():
            sessions = generate_weekly_fitness_plan(ctx.db, ctx.user_id, ctx.profile)
            return AgentResult(
                agent_name=self.name,
                intent="fitness_plan",
                response_text=(
                    f"Generated a progressive 7-day **{ctx.profile.pet_category.title()} PET** plan ({sessions[0].phase}).\n"
                    f"Targets: 100m `{targets['100m']}`, 800m `{targets['800m']}`, Long Jump `{targets['long_jump']}`."
                ),
                tools_called=["generate_weekly_fitness_plan"],
            )

        return AgentResult(
            agent_name=self.name,
            intent="fitness_status",
            response_text=(
                f"### CAPF PET Readiness ({ctx.profile.pet_category.title()} Standards)\n"
                f"- **100m Target:** {targets['100m']} (Your PB: {pbs['run_100m_sec'] or 'Not logged'}s)\n"
                f"- **800m Target:** {targets['800m']} (Your PB: {pbs['run_800m_sec'] or 'Not logged'}s)\n"
                f"- **Long Jump Target:** {targets['long_jump']} (Your PB: {pbs['long_jump_m'] or 'Not logged'}m)\n"
                f"- **Shot Put Target:** {targets['shot_put']} (Your PB: {pbs['shot_put_m'] or 'Not logged'}m)\n\n"
                f"Always include 6-min dynamic warm-up & calf/hamstring cooldown."
            ),
            tools_called=["compute_fitness_summary"],
        )


class RevisionAgent(BaseAgent):
    name = "RevisionAgent"
    role = "Spaced Repetition & Mistake Notebook Curator"

    async def execute(self, ctx: AgentContext) -> AgentResult:
        due = get_due_revisions(ctx.db, ctx.user_id)
        return AgentResult(
            agent_name=self.name,
            intent="revision_queue",
            response_text=(
                f"### Smart Revision Queue Today\n"
                f"- **Due Syllabus Chapters:** {len(due['due_topics'])}\n"
                f"- **Due Flashcards:** {len(due['due_flashcards'])}\n"
                f"- **High-Lapse Topics (Repeatedly Forgotten):** {len(due['high_lapse_topics'])}\n"
                f"- **Mistake Notebook Entries:** {len(due['mistakes'])}\n\n"
                f"Configured SRS intervals: `{ctx.profile.srs_intervals_days}` days."
            ),
            tools_called=["get_due_revisions"],
        )


class PerformanceAnalyticsAgent(BaseAgent):
    name = "PerformanceAnalyticsAgent"
    role = "Exam Speed, Accuracy & Weekly Audit Analyst"

    async def execute(self, ctx: AgentContext) -> AgentResult:
        if "weekly" in ctx.message.lower() or "sunday" in ctx.message.lower():
            w = generate_weekly_report(ctx.db, ctx.user_id, ctx.profile)
            return AgentResult(
                agent_name=self.name,
                intent="weekly_report",
                response_text=f"### Weekly Sunday Audit\n{w.narrative_report}\n\n**Next Week Priorities:**\n"
                + "\n".join(f"- {r}" for r in w.recommendations),
                tools_called=["generate_weekly_report"],
            )

        dash = get_dashboard_overview(ctx.db, ctx.user_id, ctx.profile)
        return AgentResult(
            agent_name=self.name,
            intent="performance_summary",
            response_text=(
                f"### CAPF Preparation Snapshot\n"
                f"- **Days to Exam ({dash['exam_countdown']['exam_date']}):** {dash['exam_countdown']['days_remaining']} days\n"
                f"- **Syllabus Completion:** {dash['syllabus_completion_pct']}%\n"
                f"- **Accountability Today:** {dash['today_summary']['accountability_score']}/100\n"
                f"- **Streak:** {dash['streak_days']} days"
            ),
            tools_called=["get_dashboard_overview"],
        )
