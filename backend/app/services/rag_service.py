import math
import re
from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from app.models.models import CurrentAffairsItem, MistakeEntry, QuestionBankItem, SyllabusNode

TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text) if len(t) > 1]


class LocalRAGService:
    """Lightweight, zero-external-dependency TF-IDF + cosine similarity retriever
    across UPSC CAPF AC syllabus, Current Affairs knowledge repo, Mistake Notebook, and QBank.
    """

    def retrieve(self, db: Session, user_id: int, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        docs: list[dict[str, Any]] = []

        for node in db.query(SyllabusNode).all():
            text = (
                f"{node.paper} {node.subject} {node.topic} {node.subtopic} {node.chapter} "
                f"{' '.join(node.micro_objectives or [])} {' '.join(node.recommended_sources or [])}"
            )
            docs.append(
                {
                    "id": f"syllabus:{node.code}",
                    "source_type": "Official Syllabus",
                    "title": f"{node.subject} — {node.chapter}",
                    "snippet": "; ".join(node.micro_objectives or []),
                    "meta": {"paper": node.paper, "subject": node.subject, "sources": node.recommended_sources},
                    "text": text,
                }
            )

        ca_items = (
            db.query(CurrentAffairsItem)
            .filter((CurrentAffairsItem.user_id == user_id) | (CurrentAffairsItem.user_id.is_(None)))
            .all()
        )
        for item in ca_items:
            docs.append(
                {
                    "id": f"ca:{item.id}",
                    "source_type": "Current Affairs Repo",
                    "title": item.title,
                    "snippet": f"{item.summary} | CAPF Link: {item.why_capf}",
                    "meta": {"category": item.category, "static_link": item.static_link},
                    "text": f"{item.title} {item.category} {item.summary} {item.why_capf} {item.static_link}",
                }
            )

        for m in db.query(MistakeEntry).filter(MistakeEntry.user_id == user_id).all():
            docs.append(
                {
                    "id": f"mistake:{m.id}",
                    "source_type": "Mistake Notebook",
                    "title": f"{m.subject} ({m.topic or 'Concept Review'})",
                    "snippet": f"Flaw: {m.concept_flaw} | Lesson: {m.lesson_learned}",
                    "meta": {"subject": m.subject},
                    "text": f"{m.subject} {m.topic} {m.question_text} {m.concept_flaw} {m.lesson_learned}",
                }
            )

        for q in db.query(QuestionBankItem).limit(50).all():
            docs.append(
                {
                    "id": f"qbank:{q.id}",
                    "source_type": q.source_label,
                    "title": f"{q.subject}: {q.topic}",
                    "snippet": f"Q: {q.question_text[:120]}... | Explanation: {q.explanation}",
                    "meta": {"subject": q.subject},
                    "text": f"{q.subject} {q.topic} {q.question_text} {q.explanation}",
                }
            )

        if not docs:
            return []

        q_tokens = _tokenize(query)
        if not q_tokens:
            return docs[:top_k]

        tokenized_docs = [_tokenize(d["text"]) for d in docs]
        df: Counter[str] = Counter()
        for tokens in tokenized_docs:
            for tok in set(tokens):
                df[tok] += 1

        n_docs = len(docs)
        q_tf = Counter(q_tokens)
        q_vec = {
            tok: (1 + math.log(freq)) * math.log((n_docs + 1) / (df.get(tok, 0) + 1))
            for tok, freq in q_tf.items()
        }
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scored: list[tuple[float, dict[str, Any]]] = []
        for doc, tokens in zip(docs, tokenized_docs):
            if not tokens:
                continue
            d_tf = Counter(tokens)
            dot = 0.0
            d_sq = 0.0
            for tok, freq in d_tf.items():
                w = (1 + math.log(freq)) * math.log((n_docs + 1) / (df.get(tok, 0) + 1))
                d_sq += w * w
                if tok in q_vec:
                    dot += w * q_vec[tok]
            sim = dot / ((math.sqrt(d_sq) or 1.0) * q_norm)
            if sim > 0.02:
                doc_copy = {k: v for k, v in doc.items() if k != "text"}
                doc_copy["score"] = round(sim, 4)
                scored.append((sim, doc_copy))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored[:top_k]]


rag_service = LocalRAGService()
