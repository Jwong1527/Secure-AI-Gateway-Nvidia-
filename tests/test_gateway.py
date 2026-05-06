from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def login(username: str, password: str) -> str:
    response = client.post("/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_healthz() -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_inference_requires_authentication() -> None:
    response = client.post("/v1/inference", json={"model_name": "llama", "prompt": "hello"})
    assert response.status_code == 401


def test_admin_can_run_inference_and_read_audit_log() -> None:
    token = login("admin", "admin-password")
    response = client.post(
        "/v1/inference",
        headers={"Authorization": f"Bearer {token}"},
        json={"model_name": "llama", "prompt": "Summarize secure AI gateways."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["backend"] == "mock-nvidia-backend"
    assert body["model_name"] == "llama"

    audit = client.get("/admin/audit", headers={"Authorization": f"Bearer {token}"})
    assert audit.status_code == 200
    assert any(event["event_type"] == "model.inference" for event in audit.json())


def test_read_only_user_cannot_infer() -> None:
    token = login("viewer", "viewer-password")
    response = client.post(
        "/v1/inference",
        headers={"Authorization": f"Bearer {token}"},
        json={"model_name": "llama", "prompt": "hello"},
    )
    assert response.status_code == 403


def test_analyst_model_allowlist_blocks_deepseek() -> None:
    token = login("analyst", "analyst-password")
    response = client.post(
        "/v1/inference",
        headers={"Authorization": f"Bearer {token}"},
        json={"model_name": "deepseek", "prompt": "hello"},
    )
    assert response.status_code == 403
