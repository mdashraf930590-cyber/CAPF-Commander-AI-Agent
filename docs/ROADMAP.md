# CAPF COMMANDER — Development Roadmap

## Phase 1: Foundation, Syllabus Intelligence & Personalized Profile (MVP Core)
- FastAPI + SQLAlchemy + SQLite database setup and JWT authentication
- Official UPSC CAPF AC 2026/2027 syllabus tree (Paper I, Paper II, PST/PET, Interview)
- Personalized profile seeded from user onboarding (`CAPF AC 2027 - July 4, 2027`, Working/College `2–3.5 hrs/day`, Beginner `0–15%`, All subjects prioritized, Male PET, Beginner fitness, Simple English, Gemini + Ollama/Offline fallback)
- Clear separation of `is_sample` demo records vs real user progress

## Phase 2: Intelligent Planner, Fitness Coach & Spaced Repetition
- Burnout-safe daily schedule generator with Pomodoro, interleaving, and Minimum Viable Plan (MVP) mode
- Dynamic missed-session reorganizer
- Progressive Male/Female PET trainer with warm-up, cooldown, recovery days, and PB benchmark tracking
- Spaced repetition engine (Day 1, 3, 7, 15, 30) + Mistake Notebook + Flashcards

## Phase 3: Multi-Agent AI, RAG, Current Affairs & Exam Simulator
- ChiefOrchestratorAgent + 8 specialized agents with tool calling and `agent_runs` audit log
- Configurable LLM router (Gemini, OpenAI, Anthropic, Local Ollama, and intelligent offline fallback)
- Local RAG index over syllabus micro-objectives, Current Affairs notes, and Mistake Notebook
- Daily Current Affairs RSS fetcher + 10–15 daily CAPF MCQs
- Paper I timed exam simulator (`+2 / -0.67`) & Paper II Essay/Précis/Counter-argument evaluator

## Phase 4: Autonomous Scheduler, Reminders & Optional Integrations
- APScheduler autonomous background jobs (Morning Briefing, 1-minute Reminder Tick, EOD Accountability Report, Sunday Weekly Report)
- Anti-spam escalation logic & daily accountability scoring
- Optional verified integrations: Browser Notifications, SMTP Email, Telegram/Webhook, ICS Calendar Export / Google Calendar OAuth setup guide

## Phase 5: Modern Responsive Web UI, Verification & Documentation
- Next.js + TypeScript + Tailwind dashboard with all 12+ requested command widgets, visual calendar, charts, Pomodoro timer, and AI Chat
- Comprehensive pytest suite (unit + integration + end-to-end autonomous workflow verification)
- Frontend TypeScript & production build verification + live end-to-end verification
- Full setup, environment, and deployment documentation (`README.md`, `SETUP_AND_DEPLOYMENT.md`, `INTEGRATIONS.md`)
