import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from sqlalchemy.orm import Session

from app.models.models import AgentRun, UserProfile


@dataclass
class AgentContext:
    db: Session
    user_id: int
    profile: UserProfile
    message: str = ""
    language: str = "english"
    rag_hits: list[dict[str, Any]] = field(default_factory=list)
    state: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    agent_name: str
    intent: str
    response_text: str
    tools_called: list[str] = field(default_factory=list)
    citations: list[dict[str, str]] = field(default_factory=list)
    requires_approval: bool = False
    proposed_action: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseAgent:
    name: str = "BaseAgent"
    role: str = "Generalist"

    async def run_with_retry(
        self, fn: Callable[[], Awaitable[AgentResult]], retries: int = 2
    ) -> AgentResult:
        last_err: Exception | None = None
        for attempt in range(retries + 1):
            try:
                return await fn()
            except Exception as exc:
                last_err = exc
                if attempt == retries:
                    raise
        raise last_err or RuntimeError("Unknown agent error")

    def log_run(
        self,
        db: Session,
        user_id: int,
        intent: str,
        input_summary: str,
        result: AgentResult,
        latency_ms: int,
        status: str = "completed",
    ) -> AgentRun:
        run = AgentRun(
            user_id=user_id,
            agent_name=result.agent_name,
            intent=intent,
            input_summary=input_summary[:500],
            output_summary=result.response_text[:800],
            tools_called=result.tools_called,
            status="pending_approval" if result.requires_approval else status,
            requires_approval=result.requires_approval,
            approved=None if result.requires_approval else True,
            proposed_action=result.proposed_action,
            latency_ms=latency_ms,
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        return run


async def timed_agent_call(agent: BaseAgent, ctx: AgentContext, coro: Awaitable[AgentResult]) -> tuple[AgentResult, int]:
    t0 = time.perf_counter()
    res = await coro
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    return res, elapsed_ms
