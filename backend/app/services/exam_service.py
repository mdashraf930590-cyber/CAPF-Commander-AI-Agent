import json
import re
from typing import Any

from sqlalchemy.orm import Session

from app.data.capf_syllabus_seed import OFFICIAL_EXAM_INFO
from app.models.models import (
    MistakeEntry,
    MockTestAttempt,
    Paper2Submission,
    QuestionBankItem,
    SyllabusNode,
    UserProfile,
    UserSyllabusProgress,
)
from app.services.llm_provider import llm_service


def evaluate_paper1_attempt(
    db: Session,
    user_id: int,
    test_title: str,
    test_type: str,
    duration_seconds: int,
    answers: list[dict[str, Any]],
) -> dict[str, Any]:
    """Grade Paper I mock using exact UPSC CAPF AC marking (+2 correct, -2/3 wrong)."""
    q_ids = [a["question_id"] for a in answers]
    questions = {
        q.id: q for q in db.query(QuestionBankItem).filter(QuestionBankItem.id.in_(q_ids)).all()
    }

    marks_correct = OFFICIAL_EXAM_INFO["paper1_marking"]["marks_per_correct"]
    neg_per_wrong = OFFICIAL_EXAM_INFO["paper1_marking"]["negative_fraction"] * marks_correct

    correct = 0
    wrong = 0
    unattempted = 0
    subject_stats: dict[str, dict[str, Any]] = {}
    detailed_review: list[dict[str, Any]] = []
    auto_mistakes = 0

    for ans in answers:
        q = questions.get(ans["question_id"])
        if not q:
            continue
        sel = ans.get("selected_index")
        subj = q.subject
        if subj not in subject_stats:
            subject_stats[subj] = {"total": 0, "correct": 0, "wrong": 0, "unattempted": 0, "accuracy": 0.0}
        subject_stats[subj]["total"] += 1

        if sel is None:
            unattempted += 1
            subject_stats[subj]["unattempted"] += 1
            status = "unattempted"
        elif sel == q.correct_index:
            correct += 1
            subject_stats[subj]["correct"] += 1
            status = "correct"
        else:
            wrong += 1
            subject_stats[subj]["wrong"] += 1
            status = "wrong"
            # Automatically capture wrong answer into Mistake Notebook
            db.add(
                MistakeEntry(
                    user_id=user_id,
                    subject=q.subject,
                    topic=q.topic,
                    question_text=q.question_text,
                    user_answer=q.options[sel] if 0 <= sel < len(q.options) else str(sel),
                    correct_answer=q.options[q.correct_index],
                    concept_flaw=f"Selected wrong option in {test_title}.",
                    lesson_learned=q.explanation,
                    source_type=test_type,
                    is_sample=False,
                )
            )
            auto_mistakes += 1

        detailed_review.append(
            {
                "question_id": q.id,
                "subject": q.subject,
                "topic": q.topic,
                "question_text": q.question_text,
                "options": q.options,
                "selected_index": sel,
                "correct_index": q.correct_index,
                "status": status,
                "explanation": q.explanation,
                "source_label": q.source_label,
            }
        )

    total_q = len(detailed_review)
    attempted = correct + wrong
    raw_score = round(correct * marks_correct - wrong * neg_per_wrong, 2)
    max_score = round(total_q * marks_correct, 2)
    neg_lost = round(wrong * neg_per_wrong, 2)
    accuracy = round((correct / attempted) * 100.0, 1) if attempted > 0 else 0.0

    weak_topics: list[str] = []
    for subj, st in subject_stats.items():
        att = st["correct"] + st["wrong"]
        st["accuracy"] = round((st["correct"] / att) * 100.0, 1) if att > 0 else 0.0
        if att > 0 and st["accuracy"] < 60.0:
            weak_topics.append(subj)

        # Propagate performance back to syllabus progress mastery
        nodes = db.query(SyllabusNode).filter(SyllabusNode.subject.ilike(f"%{subj}%")).all()
        for node in nodes:
            prog = (
                db.query(UserSyllabusProgress)
                .filter_by(user_id=user_id, node_id=node.id)
                .first()
            )
            if prog and prog.status != "not_started" and att > 0:
                if st["accuracy"] < 50.0:
                    prog.status = "needs_revision"
                    prog.lapse_count += 1
                else:
                    prog.mastery_score = round((prog.mastery_score * 0.7) + (st["accuracy"] * 0.3), 1)

    attempt = MockTestAttempt(
        user_id=user_id,
        test_title=test_title,
        test_type=test_type,
        total_questions=total_q,
        attempted=attempted,
        unattempted=unattempted,
        correct=correct,
        wrong=wrong,
        raw_score=raw_score,
        max_score=max_score,
        negative_marks_lost=neg_lost,
        accuracy_pct=accuracy,
        duration_seconds=duration_seconds,
        subject_breakdown=subject_stats,
        weak_topics=weak_topics,
        is_sample=False,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return {
        "attempt": attempt,
        "auto_mistakes_logged": auto_mistakes,
        "detailed_review": detailed_review,
    }


async def evaluate_paper2_submission(
    db: Session,
    user_id: int,
    profile: UserProfile,
    task_type: str,
    prompt: str,
    source_passage: str,
    submission_text: str,
    target_word_limit: int,
) -> Paper2Submission:
    """Transparent rubric-based evaluation for Paper II Essays, Precis, Counter-Arguments & Reports."""
    words = re.findall(r"\b\w+\b", submission_text)
    word_count = len(words)
    sentences = [s.strip() for s in re.split(r"[.!?]+", submission_text) if s.strip()]
    avg_sentence_len = word_count / max(1, len(sentences))

    # Deterministic baseline metrics (0..10 per dimension)
    ratio = word_count / max(1, target_word_limit)
    if 0.85 <= ratio <= 1.15:
        word_limit_score = 9.0
    elif 0.70 <= ratio <= 1.30:
        word_limit_score = 7.0
    else:
        word_limit_score = 4.5

    lower = submission_text.lower()
    structure_markers = ["however", "moreover", "consequently", "furthermore", "firstly", "secondly", "conclusion", "way forward", "for:", "against:", "therefore"]
    marker_hits = sum(1 for m in structure_markers if m in lower)
    structure_score = min(9.5, 5.0 + min(len(sentences) / 4.0, 2.5) + min(marker_hits * 0.8, 2.0))

    prompt_tokens = {w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", prompt)}
    text_tokens = {w.lower() for w in words}
    overlap = len(prompt_tokens & text_tokens)
    relevance_score = min(9.5, 5.5 + min(overlap * 0.9, 4.0))

    grammar_clarity = 8.0 if 10 <= avg_sentence_len <= 24 else 6.5
    argument_depth = min(9.0, 5.5 + min(word_count / 80.0, 3.5))
    if task_type == "counter_argument":
        has_both = ("for" in lower or "support" in lower) and ("against" in lower or "concern" in lower or "however" in lower)
        if not has_both:
            argument_depth = max(4.0, argument_depth - 2.5)

    rubric = {
        "structure_and_flow": round(structure_score, 1),
        "capf_relevance": round(relevance_score, 1),
        "argument_quality": round(argument_depth, 1),
        "grammar_and_clarity": round(grammar_clarity, 1),
        "word_limit_adherence": round(word_limit_score, 1),
    }

    max_score = 15.0 if task_type == "precis" else 20.0 if task_type in ("essay", "counter_argument") else 10.0
    overall = round((sum(rubric.values()) / 50.0) * max_score, 1)

    fallback_feedback = (
        f"**Word Count:** {word_count} words (Target: ~{target_word_limit}).\n"
        f"**Strengths:** Structure score {rubric['structure_and_flow']}/10, Relevance {rubric['capf_relevance']}/10.\n"
        f"**Improvements for UPSC CAPF Paper II:**\n"
        f"1. Keep paragraphs crisp (3-4 lines) with concrete Indian constitutional, MHA/PIB data, or historical examples.\n"
        f"2. {'Ensure explicit FOR and AGAINST subheadings with balanced points.' if task_type == 'counter_argument' else 'End with a practical, administrative Way Forward.'}\n"
        f"3. {'Stick strictly to ~1/3rd length in third-person indirect speech.' if task_type == 'precis' else f'Aim within +/-10% of {target_word_limit} words.'}"
    )

    llm_res = await llm_service.generate(
        prompt=(
            f"Evaluate this UPSC CAPF Paper II ({task_type}) response objectively.\n"
            f"Prompt: {prompt}\nTarget Word Limit: {target_word_limit} | Actual Word Count: {word_count}\n"
            f"Candidate Response:\n{submission_text}\n\n"
            f"Provide concise feedback covering: (1) Structure & Intro/Conclusion, (2) Content/CAPF Relevance, "
            f"(3) Grammar & Clarity improvements, and (4) 2 specific rewrites to raise marks."
        ),
        system_prompt="You are a strict, encouraging UPSC CAPF AC Paper II examiner.",
        profile=profile,
        fallback_text=fallback_feedback,
    )

    record = Paper2Submission(
        user_id=user_id,
        task_type=task_type,
        prompt=prompt,
        source_passage=source_passage,
        submission_text=submission_text,
        word_count=word_count,
        target_word_limit=target_word_limit,
        rubric_scores=rubric,
        overall_score=overall,
        max_score=max_score,
        feedback=llm_res.text,
        is_sample=False,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
