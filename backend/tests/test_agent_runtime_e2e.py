"""End-to-end test for AgentRuntime integration path."""
import os
os.environ["DATAAGENT_USE_AGENT_RUNTIME"] = "true"

from app.core.config import get_settings
get_settings.cache_clear()

from app.main import create_app
from fastapi.testclient import TestClient

client = TestClient(create_app())
r = client.post("/api/v1/auth/login", json={"usernameOrEmail": "admin", "password": "admin521"})
assert r.status_code == 200, f"Login failed: {r.text}"
AUTH = {"Authorization": f"Bearer {r.json()['accessToken']}"}

# Create datasource with sales data
r = client.post("/api/v1/datasources", json={
    "name": "e2e_sales",
    "type": "sqlite",
    "config": {"database_path": "data/test_sales.db"},
}, headers=AUTH)
assert r.status_code in {200, 201}, f"Datasource creation failed: {r.text}"
ds_id = r.json()["id"]
print(f"Datasource: {ds_id}")

# Run agent task via new runtime path
r = client.post("/api/v1/agent/tasks", json={
    "question": "analyze sales trend",
    "datasource_id": ds_id,
    "domain": "enterprise",
}, headers=AUTH)
assert r.status_code == 202, f"Agent task failed: {r.text}"
task = r.json()
print(f"Task: {task['id']} status={task['status']}")

if task["status"] == "completed":
    result = task["result"]
    print(f"Confidence: {result['confidence']}")
    print(f"Report: {result['report_title']}")
    print(f"Content preview: {result['content'][:300]}")
    print("AGENT RUNTIME E2E SUCCESS!")
else:
    print(f"FAILED: {task.get('error', 'unknown')}")

get_settings.cache_clear()
