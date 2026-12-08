# Setup & Deployment Guide

## Environment Variables
Copy `.env.example` to `.env` in `capf-commander/`:
- `SECRET_KEY`: Random 32+ char string for JWT signing
- `DATABASE_URL`: Defaults to `sqlite:///./capf_commander.db` (switch to `postgresql+psycopg://...` for PostgreSQL)
- `CORS_ORIGINS`: Comma-separated allowed frontend URLs (e.g., `http://localhost:3000`)
- `GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `OLLAMA_BASE_URL`: Optional (can also be configured per-user inside Settings UI)

## Running Tests
### Backend (Pytest)
```bash
cd capf-commander/backend
.venv/bin/pytest -v
```

### Frontend (TypeScript & Production Build)
```bash
cd capf-commander/frontend
npm run build
```

## Docker Deployment
```bash
cd capf-commander
cp .env.example .env
docker compose up --build -d
```
- Frontend available at `http://localhost:3000`
- Backend API & Swagger docs at `http://localhost:8000/docs`
