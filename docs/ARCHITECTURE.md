# CAPF COMMANDER — System Architecture & Technical Specification

## 1. System Overview

**CAPF COMMANDER** is an autonomous, multi-agent UPSC CAPF (Assistant Commandants) preparation platform combining:
- **Official CAPF AC Syllabus Intelligence** (Paper I, Paper II, PST/PET, Interview/Personality Test)
- **Adaptive Study & Routine Planning** (burnout-safe scheduling, Pomodoro, interleaving, dynamic missed-session reorganization, Minimum Viable Plan mode)
- **Autonomous Accountability & Notifications** (APScheduler jobs for pre-session, start, overdue escalation, EOD reports, and Sunday weekly reviews)
- **Physical Fitness & PET Coaching** (gender-specific official PET standards, progressive training phases, warm-up/cooldown, injury guardrails)
- **Daily Current Affairs & Searchable GK Repository** (RSS ingestion + CAPF static mapping + 10–15 daily MCQs)
- **AI Faculty Tutor, RAG & Paper I/II Evaluation** (English/Hinglish explanations, timed Paper I simulator with +2/-0.67 marking, Paper II rubric evaluator)
- **Spaced Repetition & Mistake Notebook** (Day 1/3/7/15/30 adaptive intervals, lapse tracking, flashcards)

---

## 2. High-Level Architecture

```text
+-------------------------------------------------------------------+
|                   Next.js Web App (Frontend)                      |
|  Dashboard | Syllabus | Planner | Fitness | Current Affairs |     |
|  AI Tutor & Exam Lab | Revision | Analytics | Integrations/Settings|
+---------------------------------+---------------------------------+
                                  | REST / JSON + JWT Bearer Auth
                                  v
+-------------------------------------------------------------------+
|                     FastAPI Backend (Python 3.13)                 |
|  Auth | Profile | Syllabus | Planner | Fitness | Current Affairs  |
|  Exams/Paper II | Revision | Analytics | Notifications | Agents   |
+----------------+--------------------------------+-----------------+
                 |                                |
                 v                                v
+--------------------------------+   +------------------------------+
|   Multi-Agent Orchestrator     |   |   APScheduler Background     |
|   (StateGraph + Tool Calling)  |   |   Autonomous Jobs            |
|                                |   |  - 06:00 Morning Briefing    |
|  1. ChiefOrchestratorAgent     |   |  - Every 1m Reminder Check   |
|  2. SyllabusIntelligenceAgent  |   |  - 21:30 EOD Accountability  |
|  3. StudyPlannerAgent          |   |  - Sunday 20:00 Weekly Report|
|  4. ReminderAccountabilityAgent|   +--------------+---------------+
|  5. CurrentAffairsAgent        |                  |
|  6. AITutorAgent               |                  v
|  7. FitnessPETCoachAgent       |   +------------------------------+
|  8. RevisionAgent              |   |  Notification & Integration  |
|  9. PerformanceAnalyticsAgent  |   |  Gateway                     |
+----------------+---------------+   |  - In-App / Web Push         |
                 |                   |  - SMTP Email                |
                 v                   |  - Telegram / Webhook        |
+--------------------------------+   |  - Google Calendar / ICS     |
|  LLM & RAG Layer               |   +------------------------------+
|  - Gemini / OpenAI / Anthropic |
|  - Local Ollama                |
|  - Deterministic Offline Engine|
|  - TF-IDF / Vector Knowledge   |
+----------------+---------------+
                 |
                 v
+-------------------------------------------------------------------+
|             SQLAlchemy ORM -> SQLite (Default) / PostgreSQL       |
+-------------------------------------------------------------------+
```

---

## 3. Project Folder Structure

```text
capf-commander/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint + lifespan scheduler
│   │   ├── core/
│   │   │   ├── config.py            # Environment & runtime settings
│   │   │   ├── database.py          # SQLAlchemy engine & session management
│   │   │   └── security.py          # Password hashing & JWT tokens
│   │   ├── models/
│   │   │   └── models.py            # All relational DB models (SQLAlchemy 2.0)
│   │   ├── schemas/
│   │   │   └── schemas.py           # Pydantic v2 request/response schemas
│   │   ├── data/
│   │   │   └── capf_syllabus_seed.py # Official UPSC CAPF AC syllabus, PET, sample data
│   │   ├── services/
│   │   │   ├── llm_provider.py      # Gemini / OpenAI / Anthropic / Ollama / Offline router
│   │   │   ├── rag_service.py       # Local semantic/TF-IDF RAG over syllabus, CA & mistakes
│   │   │   ├── planner_service.py   # Timetable generation, Pomodoro, reorganization, MVP
│   │   │   ├── fitness_service.py   # PET benchmarks, progressive workout plans, PB tracking
│   │   │   ├── revision_service.py  # Spaced repetition (1/3/7/15/30d), flashcards, mistakes
│   │   │   ├── current_affairs_service.py # RSS fetcher, CAPF note builder, daily MCQs
│   │   │   ├── exam_service.py      # Paper I simulator (+2/-0.67) & Paper II evaluator
│   │   │   ├── analytics_service.py # Accountability score, EOD & weekly Sunday reports
│   │   │   ├── notification_service.py # Reminder state machine, SMTP, Telegram, ICS/GCal
│   │   │   └── scheduler_service.py # APScheduler autonomous background jobs
│   │   ├── agents/
│   │   │   ├── base.py              # BaseAgent, AgentState, ToolRegistry, retry & audit log
│   │   │   ├── specialized.py       # 8 domain agents
│   │   │   └── orchestrator.py      # ChiefOrchestratorAgent (StateGraph-style routing)
│   │   └── api/
│   │       ├── deps.py              # Current user dependency
│   │       └── routes/              # Modular API routers
│   │           ├── auth.py
│   │           ├── profile.py
│   │           ├── syllabus.py
│   │           ├── planner.py
│   │           ├── reminders.py
│   │           ├── fitness.py
│   │           ├── current_affairs.py
│   │           ├── tutor.py
│   │           ├── revision.py
│   │           ├── exams.py
│   │           ├── analytics.py
│   │           ├── agents.py
│   │           └── integrations.py
│   ├── tests/                       # Pytest unit & end-to-end integration tests
│   └── pyproject.toml
├── frontend/                        # Next.js 15/16 App Router + TypeScript + Tailwind
│   ├── src/
│   │   ├── app/                     # App routes & pages
│   │   ├── components/              # Modular dashboard, charts, modals, timers, chat
│   │   └── lib/                     # Typed API client, formatters, state helpers
│   └── package.json
├── docs/
│   ├── ARCHITECTURE.md
│   ├── ROADMAP.md
│   ├── SETUP_AND_DEPLOYMENT.md
│   └── INTEGRATIONS.md
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## 4. Database Schema (Core Entities)

| Table | Purpose | Key Columns |
| :--- | :--- | :--- |
| `users` | Auth & account metadata | `id`, `email`, `hashed_password`, `full_name`, `created_at` |
| `user_profiles` | Personalization & routine baseline | `user_id`, `target_exam`, `exam_date`, `daily_study_minutes`, `daily_pt_minutes`, `wake_time`, `sleep_time`, `work_start`, `work_end`, `pet_category`, `fitness_baseline`, `syllabus_level`, `preferred_language`, `essay_medium`, `weak_subjects_json`, `llm_provider`, `llm_model`, `api_keys_json` |
| `syllabus_nodes` | Official CAPF AC hierarchy | `id`, `paper`, `subject`, `topic`, `subtopic`, `chapter`, `micro_objectives_json`, `weightage_priority`, `estimated_hours` |
| `user_syllabus_progress` | Per-user mastery & SRS state | `user_id`, `node_id`, `status` (`not_started`/`in_progress`/`completed`/`needs_revision`), `mastery_score`, `hours_spent`, `lapse_count`, `next_revision_date`, `revision_stage`, `last_studied_at` |
| `study_sessions` | Daily timetable blocks | `id`, `user_id`, `session_date`, `start_time`, `end_time`, `title`, `category` (`study`/`revision`/`ca`/`pt`/`mock`/`break`), `subject`, `syllabus_node_id`, `objectives_json`, `status` (`planned`/`in_progress`/`completed`/`missed`/`rescheduled`), `actual_minutes`, `difficulty_note`, `is_mvp`, `is_sample` |
| `reminders` | Proactive notification queue | `id`, `user_id`, `study_session_id`, `reminder_type` (`pre`/`start`/`overdue`/`eod`/`weekly`), `scheduled_for`, `status` (`pending`/`sent`/`acknowledged`/`escalated`), `followup_count`, `channel`, `message`, `user_response_json` |
| `fitness_plans` & `workout_logs` | PET schedule & performance logs | `workout_date`, `phase`, `workout_type`, `warmup`, `main_workout`, `cooldown`, `distance_km`, `duration_min`, `pace_min_km`, `run_100m_sec`, `run_800m_sec`, `long_jump_m`, `shot_put_m`, `rpe`, `completed`, `is_sample` |
| `current_affairs` & `ca_mcqs` | Daily CAPF news & quizzes | `published_date`, `title`, `source`, `category`, `summary`, `why_capf`, `static_link`, `paper2_angle`, `mcqs` (`question`, `options_json`, `correct_index`, `explanation`) |
| `flashcards` & `mistake_notebook` | Active recall & error tracking | `front`, `back`, `subject`, `next_due`, `interval_days`, `ease_factor`, `lapse_count`; `question_text`, `user_answer`, `correct_answer`, `concept_flaw`, `lesson_learned` |
| `mock_tests` & `paper2_submissions` | Paper I & II assessment | `test_title`, `test_type`, `total_questions`, `attempted`, `correct`, `wrong`, `raw_score`, `accuracy_pct`, `subject_breakdown_json`; `task_type` (`essay`/`precis`/`counter_argument`/`report`), `prompt`, `submission_text`, `word_count`, `rubric_scores_json`, `feedback` |
| `daily_reports` & `weekly_reports` | Accountability & trend archives | `report_date`, `accountability_score`, `planned_minutes`, `completed_minutes`, `summary_json`, `mentor_feedback` |
| `agent_runs` | Observability & approval logs | `agent_name`, `intent`, `input_summary`, `output_summary`, `tools_called_json`, `status`, `requires_approval`, `approved`, `latency_ms` |

---

## 5. Multi-Agent Responsibilities & Orchestration

1. **ChiefOrchestratorAgent**: Classifies user intent or autonomous trigger (morning briefing, missed-session recovery, doubt solving, workout adjustment, EOD review, Sunday audit), dispatches to the appropriate specialist agent(s), aggregates outputs, and gates sensitive external actions (e.g., Google Calendar writes or major weekly plan changes) behind explicit human confirmation when enabled.
2. **SyllabusIntelligenceAgent**: Audits syllabus coverage, computes priority scores using exam weightage + user weakness + days remaining until July 4, 2027, and prevents premature "mastered" flags until recall checks pass.
3. **StudyPlannerAgent**: Builds realistic daily routines (2–3.5 hrs working/college schedule), applies Pomodoro + interleaving + spaced repetition slots, triggers Minimum Viable Plan (MVP) on overloaded days, and dynamically reorganizes missed slots.
4. **ReminderAccountabilityAgent**: Executes pre-session/start/overdue notifications, runs intelligent anti-spam follow-up dialogues, computes daily accountability scores, and generates EOD reviews.
5. **CurrentAffairsAgent**: Fetches reliable RSS feeds (PIB, The Hindu, Indian Express, etc.), synthesizes CAPF-focused notes + static linkages, and produces 10–15 daily MCQs.
6. **AITutorAgent**: Explains concepts in Simple English or Hinglish using structured tables, timelines, and RAG context; creates custom practice questions while strictly honoring the **Verified PYQ Policy** (never fabricating UPSC PYQ claims).
7. **FitnessPETCoachAgent**: Builds progressive, injury-safe weekly plans calibrated to Male/Female PET standards and current baseline, tracks Personal Bests, and dials back volume if RPE/fatigue spikes.
8. **RevisionAgent**: Schedules Day 1/3/7/15/30 spaced repetition reviews, flags high-lapse topics, curates flashcards, and maintains the Mistake Notebook.
9. **PerformanceAnalyticsAgent**: Evaluates Paper I (+2 / -0.67) and Paper II rubrics, tracks negative-marking leakage, updates subject weights in the planner, and generates Sunday weekly reports.

---

## 6. Key API Endpoints

- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/demo`, `GET /api/auth/me`
- `GET/PUT /api/profile` — Personalization, routine windows, PET standards, LLM settings
- `GET /api/syllabus/tree`, `PATCH /api/syllabus/progress/{node_id}`, `GET /api/syllabus/overview`
- `GET /api/planner/today`, `POST /api/planner/generate`, `POST /api/planner/mvp`, `POST /api/planner/reorganize`, `PATCH /api/planner/sessions/{id}`
- `GET /api/reminders`, `POST /api/reminders/{id}/respond`, `POST /api/reminders/tick`
- `GET /api/fitness/plan`, `POST /api/fitness/plan/generate`, `POST /api/fitness/logs`, `GET /api/fitness/benchmarks`
- `GET /api/current-affairs`, `POST /api/current-affairs/refresh`, `POST /api/current-affairs/quiz/submit`
- `POST /api/tutor/ask`, `POST /api/tutor/generate-quiz`
- `GET /api/revision/due`, `POST /api/revision/review`, `GET/POST /api/revision/mistakes`, `GET/POST /api/revision/flashcards`
- `GET /api/exams/questions`, `POST /api/exams/paper1/submit`, `POST /api/exams/paper2/evaluate`, `GET /api/exams/history`
- `GET /api/analytics/dashboard`, `POST /api/analytics/eod-report`, `POST /api/analytics/weekly-report`
- `POST /api/agents/chat`, `GET /api/agents/runs`, `POST /api/agents/runs/{id}/approve`
- `GET/PUT /api/integrations`, `POST /api/integrations/test`, `GET /api/integrations/calendar.ics`
