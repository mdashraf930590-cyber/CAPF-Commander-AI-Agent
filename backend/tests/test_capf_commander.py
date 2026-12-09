from fastapi.testclient import TestClient
import pytest

from app.core.database import Base, engine
from app.main import app


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def auth_headers(client: TestClient):
    resp = client.post("/api/auth/demo")
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_register_and_login_flow(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={"email": "aspirant2@capf.local", "password": "Password123", "full_name": "Vikram"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "aspirant2@capf.local"

    login = client.post(
        "/api/auth/login",
        json={"email": "aspirant2@capf.local", "password": "Password123"},
    )
    assert login.status_code == 200


def test_official_syllabus_and_progress_guardrail(client: TestClient, auth_headers: dict):
    info = client.get("/api/syllabus/official-info").json()
    assert info["paper1_marking"]["total_marks"] == 250
    assert info["pet_standards"]["male"]["800m_sec"] == 225.0
    assert info["pet_standards"]["female"]["800m_sec"] == 285.0

    tree = client.get("/api/syllabus/tree", headers=auth_headers).json()
    assert len(tree) >= 20
    target = next(n for n in tree if n["code"] == "P1-GEO-01")

    upd = client.patch(
        f"/api/syllabus/progress/{target['id']}",
        json={"status": "completed", "hours_spent_delta": 2.0, "active_recall_passed": False},
        headers=auth_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "needs_revision"

    upd2 = client.patch(
        f"/api/syllabus/progress/{target['id']}",
        json={"status": "completed", "active_recall_passed": True},
        headers=auth_headers,
    )
    assert upd2.status_code == 200
    assert upd2.json()["status"] == "completed"


def test_planner_generate_mvp_and_reorganize(client: TestClient, auth_headers: dict):
    gen = client.post(
        "/api/planner/generate",
        json={"minimum_viable": False, "overwrite": True},
        headers=auth_headers,
    )
    assert gen.status_code == 200
    sessions = gen.json()
    assert len(sessions) >= 3
    total_planned = sum(s["planned_minutes"] for s in sessions if s["category"] != "pt")
    assert total_planned <= 180

    reorg = client.post(
        "/api/planner/reorganize",
        json={"missed_session_id": sessions[0]["id"], "available_minutes_remaining": 90},
        headers=auth_headers,
    )
    assert reorg.status_code == 200
    assert "Reorganized" in reorg.json()["message"]

    mvp = client.post(
        "/api/planner/generate",
        json={"minimum_viable": True, "overwrite": True},
        headers=auth_headers,
    )
    assert mvp.status_code == 200
    assert all(s["is_mvp"] for s in mvp.json())


def test_fitness_pet_benchmarks_and_workout_log(client: TestClient, auth_headers: dict):
    plan = client.get("/api/fitness/plan", headers=auth_headers)
    assert plan.status_code == 200
    assert len(plan.json()) == 7

    log_res = client.post(
        "/api/fitness/logs",
        json={
            "workout_type": "800m Pace Intervals",
            "duration_min": 35,
            "distance_km": 2.4,
            "run_100m_sec": 17.5,
            "run_800m_sec": 255.0,
            "long_jump_m": 3.1,
            "shot_put_m": 4.0,
            "rpe": 7,
        },
        headers=auth_headers,
    )
    assert log_res.status_code == 200
    pbs = log_res.json()["summary"]["personal_bests"]
    assert pbs["run_100m_sec"] == 17.5
    assert pbs["run_800m_sec"] == 255.0


def test_current_affairs_quiz_and_search(client: TestClient, auth_headers: dict):
    items = client.get("/api/current-affairs?q=CIBMS", headers=auth_headers).json()
    assert len(items) >= 1

    mcqs = client.get("/api/current-affairs/daily-mcqs?limit=10", headers=auth_headers).json()
    assert len(mcqs) >= 5
    submit = client.post(
        "/api/current-affairs/daily-mcqs/submit",
        json={"answers": [{"uid": mcqs[0]["uid"], "selected_index": mcqs[0]["correct_index"]}]},
        headers=auth_headers,
    )
    assert submit.status_code == 200
    assert submit.json()["correct"] == 1


def test_paper1_mock_negative_marking_and_mistake_capture(client: TestClient, auth_headers: dict):
    qs = client.get("/api/exams/paper1/questions?limit=5", headers=auth_headers).json()
    assert len(qs) == 5

    answers = [{"question_id": q["id"], "selected_index": 0} for q in qs]
    res = client.post(
        "/api/exams/paper1/submit",
        json={
            "test_title": "Pytest Mini Mock",
            "test_type": "mini_mock",
            "duration_seconds": 180,
            "answers": answers,
        },
        headers=auth_headers,
    )
    assert res.status_code == 200
    data = res.json()
    attempt = data["attempt"]
    expected_score = round(attempt["correct"] * 2.0 - attempt["wrong"] * (2.0 / 3.0), 2)
    assert attempt["raw_score"] == expected_score
    assert data["auto_mistakes_logged"] == attempt["wrong"]


def test_paper2_evaluation_and_revision_sm2(client: TestClient, auth_headers: dict):
    p2 = client.post(
        "/api/exams/paper2/evaluate",
        json={
            "task_type": "essay",
            "prompt": "Role of Drone Technology in Border Management",
            "submission_text": (
                "India faces complex land and riverine border security challenges across diverse terrains. "
                "Firstly, drone technology strengthens real-time surveillance and early threat detection for CAPF units. "
                "Moreover, anti-drone grids counter cross-border narcotics and arms smuggling effectively. "
                "However, technology must complement trained personnel, human intelligence, and border village welfare. "
                "Consequently, an integrated CIBMS framework ensures resilient national security and constitutional accountability."
            ),
            "target_word_limit": 300,
        },
        headers=auth_headers,
    )
    assert p2.status_code == 200
    assert p2.json()["overall_score"] > 0

    due = client.get("/api/revision/due", headers=auth_headers).json()
    assert len(due["due_flashcards"]) >= 1
    card_id = due["due_flashcards"][0]["id"]
    rev = client.post(
        "/api/revision/flashcards/review",
        json={"flashcard_id": card_id, "quality": 5},
        headers=auth_headers,
    )
    assert rev.status_code == 200
    assert rev.json()["repetitions"] >= 1


def test_multi_agent_chat_approval_reports_and_clear_sample(client: TestClient, auth_headers: dict):
    tutor = client.post(
        "/api/tutor/ask",
        json={"question": "Explain Article 32 vs Article 226 writ jurisdiction", "language": "english"},
        headers=auth_headers,
    )
    assert tutor.status_code == 200
    assert len(tutor.json()["answer"]) > 20

    chat = client.post(
        "/api/agents/chat",
        json={"message": "Generate my daily timetable for today"},
        headers=auth_headers,
    )
    assert chat.status_code == 200
    body = chat.json()
    assert body["requires_approval"] is True
    app_res = client.post(
        f"/api/agents/runs/{body['agent_run_id']}/approve?approve=true",
        headers=auth_headers,
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "approved"

    tick = client.post("/api/reminders/tick", headers=auth_headers)
    assert tick.status_code == 200

    eod = client.post("/api/analytics/eod-report", headers=auth_headers)
    assert eod.status_code == 200

    weekly = client.post("/api/analytics/weekly-report", headers=auth_headers)
    assert weekly.status_code == 200

    dash = client.get("/api/analytics/dashboard", headers=auth_headers)
    assert dash.status_code == 200
    assert dash.json()["exam_countdown"]["exam_date"] == "2027-07-04"

    ics = client.get("/api/integrations/calendar.ics", headers=auth_headers)
    assert ics.status_code == 200
    assert "BEGIN:VCALENDAR" in ics.text

    clear_res = client.post("/api/profile/clear-sample", headers=auth_headers)
    assert clear_res.status_code == 200
    dash2 = client.get("/api/analytics/dashboard", headers=auth_headers).json()
    assert dash2["has_sample_data"] is False


def test_ollama_cloud_api_key_config_resolution(client: TestClient, auth_headers: dict):
    upd = client.put(
        "/api/profile",
        json={
            "llm_provider": "ollama",
            "ollama_base_url": "http://localhost:11434",
            "ollama_model": "llama3.1",
            "api_keys": {"ollama": "test_ollama_secret_key_12345"},
        },
        headers=auth_headers,
    )
    assert upd.status_code == 200
    assert "ollama" in upd.json()["masked_api_keys"]
    status = client.get("/api/integrations/status", headers=auth_headers).json()
    assert status["llm"]["ollama_configured"] is True

    # Reset back to clean default so demo user stays offline-safe
    client.put(
        "/api/profile",
        json={"llm_provider": "gemini", "api_keys": {"ollama": ""}},
        headers=auth_headers,
    )
