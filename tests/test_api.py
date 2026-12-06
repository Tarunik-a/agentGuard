from fastapi.testclient import TestClient
from api import app

client = TestClient(app)


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_create_task_endpoint():
    response = client.post(
        "/tasks",
        json={
            "title": "API Automated Test",
            "priority": "high",
            "role": "Admin"
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "SUCCESS"


def test_invalid_priority_rejected():
    response = client.post(
        "/tasks",
        json={
            "title": "Invalid Priority Test",
            "priority": "urgent",
            "role": "Admin"
        }
    )

    assert response.status_code == 422


def test_unauthorized_creation_blocked():
    response = client.post(
        "/tasks",
        json={
            "title": "Unauthorized Test",
            "priority": "high",
            "role": "Viewer"
        }
    )

    assert response.status_code == 403

def test_view_task_as_viewer():
    create_response = client.post(
        "/tasks",
        json={
            "title": "Viewing Permission Test",
            "priority": "medium",
            "role": "Admin"
        }
    )

    task_id = create_response.json()["task"]["id"]

    response = client.get(
        f"/tasks/{task_id}",
        params={"role": "Viewer"}
    )

    assert response.status_code == 200
    assert response.json()["task"]["id"] == task_id


def test_view_task_as_admin_blocked():
    response = client.get(
        "/tasks/nonexistent-id",
        params={"role": "Admin"}
    )

    assert response.status_code == 403


def test_delete_without_approval_blocked():
    response = client.delete(
        "/tasks/nonexistent-id",
        params={
            "role": "Admin",
            "approval": False
        }
    )

    assert response.status_code == 403


def test_delete_with_approval():
    create_response = client.post(
        "/tasks",
        json={
            "title": "Deletion Permission Test",
            "priority": "high",
            "role": "Admin"
        }
    )

    task_id = create_response.json()["task"]["id"]

    response = client.delete(
        f"/tasks/{task_id}",
        params={
            "role": "Admin",
            "approval": True
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "SUCCESS"


def test_missing_task_returns_404():
    response = client.get(
        "/tasks/nonexistent-id",
        params={"role": "Viewer"}
    )

    assert response.status_code == 404

def test_invalid_ai_proposal_is_audited(monkeypatch):
    import api

    monkeypatch.setattr(
        api,
        "generate_action",
        lambda user_request: {"action": "invalid"}
    )

    response = client.post(
        "/agent/run",
        json={
            "user_request": "Do something unsupported",
            "role": "Admin"
        }
    )

    data = response.json()

    assert response.status_code == 200
    assert data["decision"] == "BLOCK"
    assert data["audit_status"] == "SAVED"

def test_pending_review_is_audited(monkeypatch):
    import api

    monkeypatch.setattr(
        api,
        "generate_action",
        lambda user_request: {
            "action": "delete_task",
            "task_id": "test-task-123"
        }
    )

    response = client.post(
        "/agent/run",
        json={
            "user_request": "Delete task test-task-123",
            "role": "Admin",
            "approval": False
        }
    )

    data = response.json()

    assert response.status_code == 200
    assert data["decision"] == "REVIEW_REQUIRED"
    assert data["audit_status"] == "SAVED"

def test_invalid_proposal_audit_failure(monkeypatch):
    import api

    monkeypatch.setattr(
        api,
        "generate_action",
        lambda user_request: {"action": "invalid"}
    )

    monkeypatch.setattr(
        api,
        "save_audit_record",
        lambda report: {
            "saved": False,
            "error": "Simulated database failure"
        }
    )

    response = client.post(
        "/agent/run",
        json={
            "user_request": "Do something unsupported",
            "role": "Admin"
        }
    )

    data = response.json()

    assert response.status_code == 200
    assert data["decision"] == "BLOCK"
    assert data["audit_status"] == "FAILED"
    assert data["audit_error"] == "Simulated database failure"