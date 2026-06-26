from app.models import Memory


def test_create_project(client):
    response = client.post("/api/projects", json={"name": "VegasPay", "description": "Payment launch"})
    assert response.status_code == 201
    body = response.json()
    assert body["dataset_name"] == "forkmind_vegaspay"


def test_memory_conflict_approval_recall_and_forget_flow(client):
    seed = client.post("/api/demo/seed")
    assert seed.status_code == 200
    seeded = seed.json()
    assert seeded["conflict"]["conflict_type"] == "date_change"
    assert seeded["decision"]["approved_memory"]["claim_value"] == "July 3 2026"
    assert seeded["decision"]["superseded_memory"]["claim_value"] == "June 30 2026"

    recall = client.post(
        "/api/recall",
        json={
            "project_id": seeded["project"]["id"],
            "query": "When is VegasPay launching, and why was the date changed?",
            "session_id": "brand_new_session",
        },
    )
    assert recall.status_code == 200
    answer = recall.json()["answer"]
    assert "July 3 2026" in answer
    assert "June 30 2026" in answer
    assert "payment integration failed final testing" in answer

    secret = client.post(
        "/api/memories",
        json={
            "project_id": seeded["project"]["id"],
            "agent_name": "Engineering Agent",
            "content": "Temporary deployment API key: demo-secret-123",
            "source": "Demo fake secret",
        },
    )
    assert secret.status_code == 201
    secret_id = secret.json()["memory"]["id"]

    before = client.post(
        "/api/recall",
        json={"project_id": seeded["project"]["id"], "query": "What is the temporary deployment API key?"},
    )
    assert "demo-secret-123" in before.json()["answer"]

    deleted = client.delete(f"/api/memories/{secret_id}")
    assert deleted.status_code == 200
    assert deleted.json()["verification"]["absent"] is True

    after = client.post(
        "/api/recall",
        json={"project_id": seeded["project"]["id"], "query": "What is the temporary deployment API key?"},
    )
    assert "demo-secret-123" not in after.json()["answer"]
    assert "No active retrievable memory" in after.json()["answer"]


def test_api_error_responses(client):
    missing = client.get("/api/memories/not-found")
    assert missing.status_code == 404


def test_graph_and_audit_endpoints(client):
    client.post("/api/demo/seed")
    graph = client.get("/api/graph")
    assert graph.status_code == 200
    assert graph.json()["graph_source"].startswith("ForkMind governance graph")
    audit = client.get("/api/audit-events")
    assert audit.status_code == 200
    assert len(audit.json()) > 0

