from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_profile, get_current_user
from app.core.database import get_db
from app.data.capf_syllabus_seed import OFFICIAL_EXAM_INFO
from app.models.models import SyllabusNode, User, UserProfile, UserSyllabusProgress
from app.schemas.schemas import SyllabusNodeOut, SyllabusProgressUpdate
from app.services.seed_service import ensure_user_syllabus_rows

router = APIRouter(prefix="/api/syllabus", tags=["syllabus"])


@router.get("/official-info")
def get_official_info():
    return OFFICIAL_EXAM_INFO


@router.get("/tree", response_model=list[SyllabusNodeOut])
def get_syllabus_tree(
    paper: str | None = None,
    subject: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_user_syllabus_rows(db, user.id)
    q = (
        db.query(SyllabusNode, UserSyllabusProgress)
        .join(UserSyllabusProgress, UserSyllabusProgress.node_id == SyllabusNode.id)
        .filter(UserSyllabusProgress.user_id == user.id)
    )
    if paper:
        q = q.filter(SyllabusNode.paper == paper)
    if subject:
        q = q.filter(SyllabusNode.subject == subject)

    rows = q.order_by(SyllabusNode.order_index).all()
    return [
        SyllabusNodeOut(
            id=n.id,
            code=n.code,
            paper=n.paper,
            subject=n.subject,
            topic=n.topic,
            subtopic=n.subtopic,
            chapter=n.chapter,
            micro_objectives=n.micro_objectives or [],
            recommended_sources=n.recommended_sources or [],
            weightage_priority=n.weightage_priority,
            estimated_hours=n.estimated_hours,
            status=p.status,
            mastery_score=p.mastery_score,
            hours_spent=p.hours_spent,
            active_recall_passed=p.active_recall_passed,
            revision_stage=p.revision_stage,
            lapse_count=p.lapse_count,
            next_revision_date=p.next_revision_date,
            notes=p.notes,
            is_sample=p.is_sample,
        )
        for n, p in rows
    ]


@router.patch("/progress/{node_id}")
def update_syllabus_progress(
    node_id: int,
    payload: SyllabusProgressUpdate,
    user: User = Depends(get_current_user),
    profile: UserProfile = Depends(get_current_profile),
    db: Session = Depends(get_db),
):
    prog = (
        db.query(UserSyllabusProgress)
        .filter_by(user_id=user.id, node_id=node_id)
        .first()
    )
    if not prog:
        raise HTTPException(status_code=404, detail="Syllabus node progress not found")

    if payload.hours_spent_delta:
        prog.hours_spent = round(prog.hours_spent + payload.hours_spent_delta, 2)
    if payload.notes is not None:
        prog.notes = payload.notes
    if payload.active_recall_passed is not None:
        prog.active_recall_passed = payload.active_recall_passed

    if payload.status is not None:
        # Enforce rule: reading once without active recall moves to 'needs_revision', not full mastery
        if payload.status == "completed" and not (payload.active_recall_passed or prog.active_recall_passed):
            prog.status = "needs_revision"
            prog.mastery_score = max(prog.mastery_score, 60.0)
            intervals = profile.srs_intervals_days or [1, 3, 7, 15, 30]
            prog.next_revision_date = date.today() + timedelta(days=intervals[0])
        else:
            prog.status = payload.status
            if payload.status == "completed":
                prog.mastery_score = max(prog.mastery_score, 80.0)
                intervals = profile.srs_intervals_days or [1, 3, 7, 15, 30]
                idx = min(prog.revision_stage, len(intervals) - 1)
                prog.next_revision_date = date.today() + timedelta(days=intervals[idx])
            elif payload.status == "in_progress":
                prog.mastery_score = max(prog.mastery_score, 30.0)

    if payload.mastery_score is not None:
        prog.mastery_score = payload.mastery_score

    prog.last_studied_at = datetime.now(timezone.utc)
    prog.is_sample = False
    db.commit()
    db.refresh(prog)
    return {
        "node_id": node_id,
        "status": prog.status,
        "mastery_score": prog.mastery_score,
        "hours_spent": prog.hours_spent,
        "active_recall_passed": prog.active_recall_passed,
        "next_revision_date": prog.next_revision_date,
        "note": (
            "Moved to Needs Revision for Day-1 Active Recall before marking fully mastered."
            if payload.status == "completed" and prog.status == "needs_revision"
            else "Progress saved."
        ),
    }
