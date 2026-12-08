from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agents.base import AgentContext
from app.agents.specialized import AITutorAgent
from app.api.deps import get_current_profile, get_current_user
from app.core.database import get_db
from app.models.models import Flashcard, MistakeEntry, User, UserProfile
from app.schemas.schemas import (
    FlashcardCreate,
    FlashcardReviewIn,
    MistakeCreate,
    TutorAskRequest,
    TutorQuizRequest,
)
from app.services.rag_service import rag_service
from app.services.revision_service import get_due_revisions, review_flashcard, schedule_topic_revision

router = APIRouter(tags=["tutor-and-revision"])
tutor_agent = AITutorAgent()


@router.post("/api/tutor/ask")
async def ask_tutor(
    payload: TutorAskRequest,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    hits = rag_service.retrieve(db, user.id, payload.question, top_k=5)
    ctx = AgentContext(
        db=db,
        user_id=user.id,
        profile=profile,
        message=payload.question,
        language=payload.language or profile.preferred_language,
        rag_hits=hits,
    )
    res = await tutor_agent.execute(ctx)
    tutor_agent.log_run(db, user.id, "tutor_ask", payload.question, res, latency_ms=10)
    quiz = []
    if payload.include_quiz:
        quiz = await tutor_agent.generate_topic_quiz(ctx, payload.subject or "Indian Polity", payload.question, count=3)
    return {
        "answer": res.response_text,
        "citations": res.citations,
        "provider": res.metadata.get("provider"),
        "used_fallback": res.metadata.get("used_fallback"),
        "practice_quiz": quiz,
    }


@router.post("/api/tutor/generate-quiz")
async def generate_quiz(
    payload: TutorQuizRequest,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    ctx = AgentContext(db=db, user_id=user.id, profile=profile, message=payload.topic or payload.subject)
    questions = await tutor_agent.generate_topic_quiz(ctx, payload.subject, payload.topic, payload.count)
    return {"subject": payload.subject, "questions": questions}


@router.get("/api/revision/due")
def due_revisions(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_due_revisions(db, user.id)


@router.post("/api/revision/schedule-topic/{node_id}")
def review_topic(
    node_id: int,
    quality: int = 4,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    prog = schedule_topic_revision(db, user.id, node_id, profile, recall_quality=quality)
    if not prog:
        raise HTTPException(status_code=404, detail="Syllabus node not found")
    return prog


@router.get("/api/revision/flashcards")
def list_flashcards(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(Flashcard).filter(Flashcard.user_id == user.id).order_by(Flashcard.next_due).all()


@router.post("/api/revision/flashcards")
def create_flashcard(
    payload: FlashcardCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    card = Flashcard(
        user_id=user.id,
        subject=payload.subject,
        front=payload.front,
        back=payload.back,
        hint=payload.hint,
        syllabus_node_id=payload.syllabus_node_id,
        next_due=date.today(),
        is_sample=False,
    )
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


@router.post("/api/revision/flashcards/review")
def submit_flashcard_review(
    payload: FlashcardReviewIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    card = review_flashcard(db, user.id, payload.flashcard_id, payload.quality)
    if not card:
        raise HTTPException(status_code=404, detail="Flashcard not found")
    return card


@router.get("/api/revision/mistakes")
def list_mistakes(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(MistakeEntry)
        .filter(MistakeEntry.user_id == user.id)
        .order_by(MistakeEntry.created_at.desc())
        .all()
    )


@router.post("/api/revision/mistakes")
def add_mistake(
    payload: MistakeCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = MistakeEntry(user_id=user.id, is_sample=False, **payload.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.patch("/api/revision/mistakes/{mistake_id}/resolve")
def resolve_mistake(
    mistake_id: int,
    resolved: bool = True,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = db.query(MistakeEntry).filter_by(id=mistake_id, user_id=user.id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Mistake entry not found")
    entry.resolved = resolved
    entry.reviewed_count += 1
    db.commit()
    db.refresh(entry)
    return entry
