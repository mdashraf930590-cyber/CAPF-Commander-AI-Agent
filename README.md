# CAPF COMMANDER — Personal UPSC CAPF AC Autonomous Study & Fitness Agent

An autonomous, multi-agent UPSC Central Armed Police Forces (Assistant Commandants) preparation platform covering Paper I, Paper II, PST/PET physical conditioning, daily current affairs, adaptive spaced repetition, mock tests, and daily/weekly accountability.

## Key Capabilities

1. **Official UPSC CAPF AC Syllabus Intelligence (`2026/2027`)**:
   - Paper I (250 Marks, 2h, 125 MCQs, `+2 / -0.67` negative marking) across all 6 official sections.
   - Paper II (200 Marks, 3h: Part A 80M Essays in English/Hindi, Part B 120M Précis, Comprehension, Counter-Arguments, Report Writing, Grammar strictly in English).
   - Stage II PST/PET (Male & Female benchmarks) & Stage III Interview (150 Marks).
   - Enforces active-recall validation before marking any chapter Mastered.
2. **Burnout-Safe Study Planner & Routine Manager**:
   - Calibrated to working/college schedules (`2–3.5 hrs/day` default), Pomodoro, interleaving, and spaced repetition.
   - Dynamic missed-session reorganizer & Busy-Day Minimum Viable Plan (MVP) mode.
3. **Autonomous Scheduler & Accountability**:
   - APScheduler jobs: `05:45` Morning Routine, `1 min` Reminder Check-In & Overdue Escalation (anti-spam capped), `21:30` EOD Report, `Sunday 20:00` Weekly Audit.
4. **PET Fitness Coach**:
   - Progressive weekly workouts with Warm-Up, Main, Cooldown, RPE fatigue guardrails, and Personal Bests vs official PET benchmarks.
5. **Daily Current Affairs & 10–15 MCQs**:
   - Live RSS ingestion (PIB, The Hindu, Indian Express) with offline curated fallback, static syllabus links, Paper II angles, and searchable repository.
6. **Multi-Agent AI & Local RAG**:
   - `ChiefOrchestratorAgent` + 8 domain agents (`SyllabusIntelligence`, `StudyPlanner`, `ReminderAccountability`, `CurrentAffairs`, `AITutor`, `FitnessPETCoach`, `Revision`, `PerformanceAnalytics`).
   - Supports Google Gemini, Local Ollama, OpenAI, Anthropic Claude, and Intelligent Offline mode.
   - Strict Verified PYQ Policy: never fabricates past-year UPSC claims.

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite)
```bash
cd capf-commander/backend
uv venv .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/uvicorn app.main:app --reload --port 8000
```

### 2. Frontend (Next.js)
```bash
cd capf-commander/frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) and click **Launch CAPF AC 2027 Personalized Demo** (or register your own account).

## Documentation
- [System Architecture](docs/ARCHITECTURE.md)
- [Development Roadmap](docs/ROADMAP.md)
- [Setup & Deployment Guide](docs/SETUP_AND_DEPLOYMENT.md)
- [Integrations Guide (Gemini, Ollama, SMTP, Telegram, Google Calendar)](docs/INTEGRATIONS.md)
