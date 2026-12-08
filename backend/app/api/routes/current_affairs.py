from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile, get_current_user
from app.core.database import get_db
from app.models.models import CurrentAffairsItem, MistakeEntry, User, UserProfile
from app.services.current_affairs_service import get_daily_mcq_challenge, refresh_daily_current_affairs

router = APIRouter(prefix="/api/current-affairs", tags=["current-affairs"])


class CAQuizSubmit(BaseModel):
    answers: list[dict[str, Any]]  # [{"uid": "1:0", "selected_index": 0}]


@router.get("")
def list_current_affairs(
    q: str | None = None,
    category: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(CurrentAffairsItem).filter(
        (CurrentAffairsItem.user_id == user.id) | (CurrentAffairsItem.user_id.is_(None))
    )
    if category:
        query = query.filter(CurrentAffairsItem.category == category)
    items = query.order_by(CurrentAffairsItem.published_date.desc(), CurrentAffairsItem.id.desc()).all()
    if q:
        needle = q.lower()
        items = [
            i
            for i in items
            if needle in i.title.lower()
            or needle in i.summary.lower()
            or needle in i.static_link.lower()
            or needle in i.category.lower()
        ]
    return items


@router.post("/refresh")
async def refresh_ca(
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    return await refresh_daily_current_affairs(db, user.id, profile)


@router.get("/daily-mcqs")
def daily_mcqs(
    limit: int = 12,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_daily_mcq_challenge(db, user.id, limit=min(15, max(5, limit)))


@router.post("/daily-mcqs/submit")
def submit_daily_ca_quiz(
    payload: CAQuizSubmit,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mcqs = {m["uid"]: m for m in get_daily_mcq_challenge(db, user.id, limit=15)}
    correct = 0
    total = 0
    results = []
    for ans in payload.answers:
        uid = ans.get("uid")
        sel = ans.get("selected_index")
        q = mcqs.get(uid)
        if not q:
            continue
        total += 1
        is_right = sel == q["correct_index"]
        if is_right:
            correct += 1
        elif sel is not None:
            opts = q["options"]
            db.add(
                MistakeEntry(
                    user_id=user.id,
                    subject="Current Events",
                    topic=q["category"],
                    question_text=q["question"],
                    user_answer=opts[sel] if 0 <= sel < len(opts) else str(sel),
                    correct_answer=opts[q["correct_index"]],
                    concept_flaw="Missed Current Affairs MCQ fact/concept.",
                    lesson_learned=q["explanation"],
                    source_type="daily_ca_quiz",
                    is_sample=False,
                )
            )
        results.append(
            {
                "uid": uid,
                "question": q["question"],
                "selected_index": sel,
                "correct_index": q["correct_index"],
                "is_correct": is_right,
                "explanation": q["explanation"],
            }
        )
    db.commit()
    return {
        "total": total,
        "correct": correct,
        "accuracy_pct": round((correct / max(1, total)) * 100.0, 1),
        "results": results,
    }
