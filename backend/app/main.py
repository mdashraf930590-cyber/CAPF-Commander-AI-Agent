from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    auth,
    current_affairs,
    exams_analytics_agents,
    fitness,
    planner,
    profile,
    reminders,
    syllabus,
    tutor_revision,
)
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.services.scheduler_service import start_scheduler, stop_scheduler
from app.services.seed_service import ensure_demo_user

settings = get_settings()


def init_db_and_seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_demo_user(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_and_seed()
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="CAPF COMMANDER API",
    version="1.0.0",
    description="Autonomous AI-powered UPSC CAPF AC Personal Study & Fitness Agent",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(syllabus.router)
app.include_router(planner.router)
app.include_router(reminders.router)
app.include_router(fitness.router)
app.include_router(current_affairs.router)
app.include_router(tutor_revision.router)
app.include_router(exams_analytics_agents.router)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": settings.app_name, "environment": settings.environment}
