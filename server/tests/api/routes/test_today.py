"""Today and Calendar share account-local dates and persisted completion state."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app import app
from kairos.api.routes.planning import current_instant
from kairos.planning import service
from tests.utils.auth import LOGIN, ORIGIN, mark_verified

HEADERS = {"Origin": ORIGIN}
DAY = "2026-03-08"
TOMORROW = "2026-03-09"


@pytest.fixture
def clock(monkeypatch):
    # 23:59 in Kolkata, and the US daylight-saving transition date.
    now = [datetime(2026, 3, 8, 18, 29, tzinfo=UTC)]
    monkeypatch.setitem(app.dependency_overrides, current_instant, lambda: now[0])
    return now


@pytest.fixture
def items(client, credentials):
    with app.state.engine.begin() as db:
        owner = db.execute(text("SELECT id FROM users WHERE email = :email"),
                           {"email": credentials["email"].lower()}).scalar_one()
        target = db.execute(text("""
            INSERT INTO tasks (user_id, scheduled_on, title) VALUES (:owner, :day, 'Read')
            RETURNING id
        """), {"owner": owner, "day": DAY}).scalar_one()
        routine = db.execute(text("""
            INSERT INTO routines (user_id, ends_on) VALUES (:owner, :end) RETURNING id
        """), {"owner": owner, "end": TOMORROW}).scalar_one()
        db.execute(text("""
            INSERT INTO routine_schedules (routine_id, effective_from, title, start_time, end_time)
            VALUES (:id, '2026-03-07', 'Old', '07:00', '07:30'),
                   (:id, :day, 'Study', '08:00', '09:00')
        """), {"id": routine, "day": DAY})
    return str(target), str(routine)


def test_today_completion_history_and_rollover(client, credentials, items, clock):
    target, routine = items
    target_url = f"/api/targets/{target}/completion"
    routine_url = f"/api/routines/{routine}/occurrences/{DAY}/completion"
    assert client.post(LOGIN, json=credentials, headers=HEADERS).status_code == 200

    def plan():
        response = client.get("/api/today")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        return response.json()

    expected = {
        "date": DAY,
        "targets": [{"id": target, "title": "Read", "scheduled_on": DAY, "completed": False}],
        "routine_occurrences": [{"routine_id": routine, "date": DAY, "title": "Study",
                                 "start_time": "08:00:00", "end_time": "09:00:00", "completed": False}],
    }
    assert plan() == expected
    for url, item in [(target_url, expected["targets"][0]), (routine_url, expected["routine_occurrences"][0])]:
        for value in (True, True, False, True):
            response = client.put(url, json={"completed": value}, headers=HEADERS)
            assert response.status_code == 200
            item["completed"] = value
            assert response.json() == item
            assert plan() == client.get(f"/api/calendar/{DAY}").json() == expected

    assert client.put(target_url, json={"completed": False}, headers=HEADERS).status_code == 200
    expected["targets"][0]["completed"] = False
    assert client.post("/api/auth/logout", headers=HEADERS).status_code == 204
    assert client.post(LOGIN, json=credentials, headers=HEADERS).status_code == 200
    assert plan() == expected
    clock[0] = clock[0].replace(minute=30)
    assert plan() == {"date": TOMORROW, "targets": [], "routine_occurrences": []}
    for url, value in [(target_url, True), (routine_url, False)]:
        assert client.put(url, json={"completed": value}, headers=HEADERS).status_code == 409
    assert client.get(f"/api/calendar/{DAY}").json() == expected


def test_account_zone_and_access(client, credentials, items, clock, delete_test_account):
    target, routine = items
    urls = [f"/api/targets/{target}/completion", f"/api/routines/{routine}/occurrences/{DAY}/completion"]
    assert client.get("/api/today").status_code == 401
    assert client.get(f"/api/calendar/{DAY}").status_code == 401
    for url in urls:
        assert client.put(url, json={"completed": True}, headers=HEADERS).status_code == 401

    clock[0] = datetime(2026, 3, 9, 3, 59, tzinfo=UTC)
    assert client.post(LOGIN, json=credentials, headers=HEADERS).status_code == 200
    assert client.get("/api/today").json()["date"] == TOMORROW
    other = {"email": f"today-{uuid4()}@example.com", "password": credentials["password"]}
    try:
        body = {**other, "time_zone": "America/New_York"}
        assert client.post("/api/auth/register", json=body, headers=HEADERS).status_code == 201
        mark_verified(other["email"])
        assert client.post(LOGIN, json=other, headers=HEADERS).status_code == 200
        empty = {"date": DAY, "targets": [], "routine_occurrences": []}
        assert client.get("/api/today").json() == client.get(f"/api/calendar/{DAY}").json() == empty
        for url in urls:
            assert client.put(url, json={"completed": True}).status_code == 403
            assert client.put(url, json={"completed": "yes"}, headers=HEADERS).status_code == 422
            assert client.put(url, json={"completed": True}, headers=HEADERS).status_code == 404
        clock[0] = clock[0].replace(hour=4, minute=0)
        assert client.get("/api/today").json()["date"] == TOMORROW
        assert client.get("/api/calendar/invalid").status_code == 422
        assert client.post(LOGIN, json=credentials, headers=HEADERS).status_code == 200
        history = client.get(f"/api/calendar/{DAY}").json()
        assert history["targets"][0]["completed"] is history["routine_occurrences"][0]["completed"] is False
    finally:
        delete_test_account(other["email"])


def test_today_read_failure(client: TestClient, credentials, monkeypatch):
    assert client.post(LOGIN, json=credentials, headers=HEADERS).status_code == 200

    def unavailable(*args):
        raise OperationalError(None, None, OSError("unavailable"))

    monkeypatch.setattr(service, "read_plan", unavailable)
    assert client.get("/api/today").status_code == 503
