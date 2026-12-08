import json
import re
from datetime import date
from typing import Any

import feedparser
import httpx
from sqlalchemy.orm import Session

from app.data.capf_syllabus_seed import build_initial_current_affairs
from app.models.models import CurrentAffairsItem, UserProfile
from app.services.llm_provider import llm_service

RSS_SOURCES = [
    ("PIB Press Releases", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3"),
    ("The Hindu National", "https://www.thehindu.com/news/national/feeder/default.rss"),
    ("Indian Express India", "https://indianexpress.com/section/india/feed/"),
]

CATEGORY_KEYWORDS = {
    "Defence & Internal Security": ["defence", "border", "bsf", "crpf", "itbp", "cisf", "ssb", "capf", "security", "drone", "army", "navy", "iaf", "drdo", "police", "cyber"],
    "Polity & Governance": ["supreme court", "parliament", "bill", "constitution", "cabinet", "election", "scheme", "ministry", "governor", "judge", "act"],
    "Economy": ["rbi", "inflation", "gdp", "budget", "gst", "export", "bank", "repo", "fiscal", "msme", "pli", "trade"],
    "Environment & Geography": ["climate", "forest", "wetland", "ramsar", "wildlife", "tiger", "solar", "monsoon", "glacier", "flood", "cyclone"],
    "Science & Technology": ["isro", "satellite", "space", "ai", "quantum", "vaccine", "biotech", "semiconductor", "missile", "radar"],
    "International Relations": ["un", "brics", "quad", "sco", "g20", "summit", "bilateral", "treaty", "embassy", "indo-pacific"],
}

STATIC_LINKS = {
    "Defence & Internal Security": "Paper I: Current Events (Security & Border Management) | Paper II: Security Essays",
    "Polity & Governance": "Paper I: Indian Polity & Constitution | Paper II: Governance Essays",
    "Economy": "Paper I: Indian Economy & Schemes | Paper II: Economic Growth Essays",
    "Environment & Geography": "Paper I: Indian & World Geography / Ecology | Paper II: Climate Essays",
    "Science & Technology": "Paper I: General Science (Space, Biotech, IT)",
    "International Relations": "Paper I: Current Events (IR) | Paper II: Foreign Policy Essays",
}


def _classify_article(text: str) -> str:
    lower = text.lower()
    best_cat = "Polity & Governance"
    best_hits = 0
    for cat, kws in CATEGORY_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in lower)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
    return best_cat


def _clean_html(raw: str) -> str:
    return re.sub(r"<[^>]+>", " ", raw or "").strip()


async def refresh_daily_current_affairs(
    db: Session, user_id: int, profile: UserProfile | None = None
) -> dict[str, Any]:
    """Fetch live RSS items from credible Indian news/PIB feeds, classify for CAPF relevance,
    generate CAPF-oriented notes & MCQs, and store in searchable repository.
    """
    today = date.today()
    fetched_entries: list[dict[str, str]] = []

    async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
        for source_name, url in RSS_SOURCES:
            try:
                resp = await client.get(url, headers={"User-Agent": "CAPF-Commander/1.0"})
                if resp.status_code != 200:
                    continue
                parsed = feedparser.parse(resp.text)
                for entry in parsed.entries[:4]:
                    title = _clean_html(entry.get("title", ""))
                    summary = _clean_html(entry.get("summary", entry.get("description", "")))[:420]
                    if title:
                        fetched_entries.append(
                            {
                                "title": title[:250],
                                "summary": summary or title,
                                "source": source_name,
                                "link": entry.get("link", ""),
                            }
                        )
            except Exception:
                continue

    if not fetched_entries:
        # Check if today already has entries; if not, generate curated dated briefing
        existing_today = (
            db.query(CurrentAffairsItem)
            .filter(CurrentAffairsItem.user_id == user_id, CurrentAffairsItem.published_date == today)
            .count()
        )
        if existing_today == 0:
            for item in build_initial_current_affairs(today)[:3]:
                db.add(CurrentAffairsItem(user_id=user_id, **item))
            db.commit()
        return {
            "live_fetched": 0,
            "mode": "offline_curated_fallback",
            "message": "Live RSS feeds were unreachable from this environment; curated CAPF digest is ready.",
        }

    # Deduplicate by title for today
    existing_titles = {
        row[0]
        for row in db.query(CurrentAffairsItem.title)
        .filter(CurrentAffairsItem.user_id == user_id, CurrentAffairsItem.published_date == today)
        .all()
    }

    added = 0
    for ent in fetched_entries[:6]:
        if ent["title"] in existing_titles:
            continue
        cat = _classify_article(f"{ent['title']} {ent['summary']}")
        static_link = STATIC_LINKS.get(cat, "Paper I: Current Events")

        # Build concise CAPF MCQs via LLM if available, else structured MCQ
        mcqs = await _generate_article_mcqs(ent["title"], ent["summary"], cat, profile)
        item = CurrentAffairsItem(
            user_id=user_id,
            published_date=today,
            title=ent["title"],
            source=ent["source"],
            source_url=ent["link"],
            category=cat,
            summary=ent["summary"],
            why_capf=f"High-relevance {cat} update for CAPF Paper I objective screening and Paper II analytical examples.",
            static_link=static_link,
            paper2_angle=f"Use '{ent['title'][:80]}' as a contemporary evidence example in Paper II Essay/Counter-Arguments.",
            mcqs=mcqs,
            is_live_fetched=True,
            is_sample=False,
        )
        db.add(item)
        existing_titles.add(ent["title"])
        added += 1

    db.commit()
    return {
        "live_fetched": added,
        "mode": "live_rss",
        "message": f"Ingested {added} fresh CAPF-relevant current affairs items from PIB/Hindu/IE feeds.",
    }


async def _generate_article_mcqs(
    title: str, summary: str, category: str, profile: UserProfile | None
) -> list[dict[str, Any]]:
    fallback = [
        {
            "question": f"With reference to '{title[:90]}', which UPSC CAPF Paper I domain does this development primarily intersect?",
            "options": [
                category,
                "Ancient Numismatics & Epigraphy",
                "Pure Coordinate Geometry",
                "Organic Polymer Nomenclature",
            ],
            "correct_index": 0,
            "explanation": f"This update maps directly to {category} under {STATIC_LINKS.get(category, 'Current Events')}.",
        },
        {
            "question": f"In a CAPF Paper II analytical essay citing '{title[:75]}', which dimension provides the strongest balanced framing?",
            "options": [
                "Constitutional mandate, institutional execution, and measurable citizen/security outcomes",
                "Purely partisan slogan without data",
                "Ignoring federal and statutory frameworks",
                "Omitting any forward-looking policy recommendation",
            ],
            "correct_index": 0,
            "explanation": "UPSC CAPF Paper II rewards multi-dimensional, constitutional, and solution-oriented framing.",
        },
    ]

    if profile is None or profile.llm_provider == "offline":
        return fallback

    prompt = (
        f"Create 2 UPSC CAPF AC Paper I pattern MCQs based on this news item.\n"
        f"Title: {title}\nSummary: {summary}\nCategory: {category}\n"
        f"Return STRICT JSON array of objects with keys: question, options (4 strings), correct_index (0-3), explanation."
    )
    res = await llm_service.generate(
        prompt=prompt,
        system_prompt="You are a UPSC CAPF AC question setter. Output valid JSON only.",
        profile=profile,
        fallback_text="",
    )
    if res.used_fallback:
        return fallback
    try:
        raw = res.text.strip()
        if "```" in raw:
            raw = raw.split("```")[1].lstrip("json").strip()
        parsed = json.loads(raw)
        if isinstance(parsed, list) and len(parsed) >= 1 and "options" in parsed[0]:
            return parsed[:3]
    except Exception:
        pass
    return fallback


def get_daily_mcq_challenge(db: Session, user_id: int, limit: int = 12) -> list[dict[str, Any]]:
    items = (
        db.query(CurrentAffairsItem)
        .filter((CurrentAffairsItem.user_id == user_id) | (CurrentAffairsItem.user_id.is_(None)))
        .order_by(CurrentAffairsItem.published_date.desc(), CurrentAffairsItem.id.desc())
        .limit(12)
        .all()
    )
    mcqs: list[dict[str, Any]] = []
    for item in items:
        for idx, m in enumerate(item.mcqs or []):
            mcqs.append(
                {
                    "uid": f"{item.id}:{idx}",
                    "ca_item_id": item.id,
                    "title": item.title,
                    "category": item.category,
                    "published_date": item.published_date,
                    "question": m.get("question", ""),
                    "options": m.get("options", []),
                    "correct_index": m.get("correct_index", 0),
                    "explanation": m.get("explanation", ""),
                }
            )
            if len(mcqs) >= limit:
                return mcqs
    return mcqs
