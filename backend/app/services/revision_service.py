from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.models import (
    Flashcard,
    MistakeEntry,
    SyllabusNode,
    UserProfile,
    UserSyllabusProgress,
)


def schedule_topic_revision(
    db: Session,
    user_id: int,
    node_id: int,
    profile: UserProfile,
    recall_quality: int = 4,
) -> UserSyllabusProgress | None:
    """Adaptive spaced repetition scheduler across configurable intervals (default Day 1, 3, 7, 15, 30)."""
    prog = (
        db.query(UserSyllabusProgress)
        .filter_by(user_id=user_id, node_id=node_id)
        .first()
    )
    if not prog:
        return None

    intervals = profile.srs_intervals_days or [1, 3, 7, 15, 30]
    today = date.today()

    if recall_quality <= 2:
        prog.lapse_count += 1
        prog.revision_stage = 0
        prog.status = "needs_revision"
        prog.mastery_score = max(25.0, prog.mastery_score - 12.0)
        prog.next_revision_date = today + timedelta(days=intervals[0])
    else:
        idx = min(prog.revision_stage, len(intervals) - 1)
        next_days = intervals[idx]
        prog.revision_stage = min(prog.revision_stage + 1, len(intervals))
        prog.next_revision_date = today + timedelta(days=next_days)
        prog.active_recall_passed = True
        prog.mastery_score = min(100.0, max(prog.mastery_score, 55.0) + recall_quality * 5.0)
        prog.status = "completed" if prog.mastery_score >= 75.0 else "needs_revision"

    prog.last_studied_at = datetime.now(timezone.utc)
    prog.is_sample = False
    db.commit()
    db.refresh(prog)
    return prog


def review_flashcard(db: Session, user_id: int, flashcard_id: int, quality: int) -> Flashcard | None:
    """SM-2 style spaced repetition update for flashcards (quality 1..5)."""
    card = db.query(Flashcard).filter_by(id=flashcard_id, user_id=user_id).first()
    if not card:
        return None

    today = date.today()
    if quality < 3:
        card.repetitions = 0
        card.interval_days = 1
        card.lapse_count += 1
    else:
        if card.repetitions == 0:
            card.interval_days = 1
        elif card.repetitions == 1:
            card.interval_days = 3
        elif card.repetitions == 2:
            card.interval_days = 7
        else:
            card.interval_days = min(60, round(card.interval_days * card.ease_factor))
        card.repetitions += 1

    ef = card.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    card.ease_factor = round(max(1.3, ef), 2)
    card.next_due = today + timedelta(days=card.interval_days)
    card.is_sample = False
    db.commit()
    db.refresh(card)
    return card


def get_due_revisions(db: Session, user_id: int) -> dict[str, Any]:
    today = date.today()
    due_topics_q = (
        db.query(SyllabusNode, UserSyllabusProgress)
        .join(UserSyllabusProgress, UserSyllabusProgress.node_id == SyllabusNode.id)
        .filter(
            UserSyllabusProgress.user_id == user_id,
            (
                (UserSyllabusProgress.next_revision_date.is_not(None))
                & (UserSyllabusProgress.next_revision_date <= today)
            )
            | (UserSyllabusProgress.status == "needs_revision"),
        )
        .all()
    )
    due_topics = [
        {
            "node_id": node.id,
            "code": node.code,
            "subject": node.subject,
            "chapter": node.chapter,
            "mastery_score": prog.mastery_score,
            "revision_stage": prog.revision_stage,
            "lapse_count": prog.lapse_count,
            "next_revision_date": prog.next_revision_date,
        }
        for node, prog in due_topics_q
    ]

    high_lapse_topics_q = (
        db.query(SyllabusNode, UserSyllabusProgress)
        .join(UserSyllabusProgress, UserSyllabusProgress.node_id == SyllabusNode.id)
        .filter(UserSyllabusProgress.user_id == user_id, UserSyllabusProgress.lapse_count >= 2)
        .all()
    )
    high_lapse = [
        {
            "node_id": n.id,
            "subject": n.subject,
            "chapter": n.chapter,
            "lapse_count": p.lapse_count,
        }
        for n, p in high_lapse_topics_q
    ]

    due_cards = (
        db.query(Flashcard)
        .filter(Flashcard.user_id == user_id, Flashcard.next_due <= today)
        .order_by(Flashcard.lapse_count.desc())
        .all()
    )
    all_cards = db.query(Flashcard).filter(Flashcard.user_id == user_id).all()
    mistakes = (
        db.query(MistakeEntry)
        .filter(MistakeEntry.user_id == user_id)
        .order_by(MistakeEntry.created_at.desc())
        .all()
    )

    return {
        "due_topics": due_topics,
        "high_lapse_topics": high_lapse,
        "due_flashcards": due_cards,
        "total_flashcards": len(all_cards),
        "mistakes": mistakes,
    }
