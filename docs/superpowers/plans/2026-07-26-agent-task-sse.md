# Agent Task SSE Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the first backend Agent Task + SSE API contract so authenticated users can create analysis tasks, query status, and stream task lifecycle events.

**Architecture:** Add a small `agent_tasks` module with dataclasses, an in-memory store, and a service that owns task lifecycle events. Expose it through `backend/app/api/v1/agent.py` using the existing Auth dependency; keep the store replaceable by PostgreSQL/Redis later.

**Tech Stack:** FastAPI, Pydantic, Python dataclasses, in-memory store for this phase, existing pytest/TestClient.

## Global Constraints

- Do not introduce fake business analysis results.
- If no real datasource is attached, fail the task with a clear error event instead of inventing results.
- Do not migrate databases in this phase.
- Do not install dependencies.
- Preserve existing Auth and Trace APIs.
- All new Agent Task APIs require authentication.

---

### Task 1: Agent Task API Contract

**Files:**
- Create: `backend/tests/test_agent_task_api.py`
- Create: `backend/app/agent_tasks/schemas.py`
- Create: `backend/app/agent_tasks/store.py`
- Create: `backend/app/agent_tasks/service.py`
- Create: `backend/app/api/v1/agent.py`
- Modify: `backend/app/api/v1/router.py`

**Interfaces:**
- Produces: `POST /api/v1/agent/tasks`, `GET /api/v1/agent/tasks/{task_id}`, `GET /api/v1/agent/tasks/{task_id}/events`
- Produces: `AgentTaskService.create_task(user_id: str, question: str) -> AgentTask`
- Produces: `AgentTaskService.get_task(task_id: str, user_id: str, is_admin: bool) -> AgentTask`
- Produces: `AgentTaskService.list_events(task_id: str, user_id: str, is_admin: bool) -> list[AgentTaskEvent]`

- [ ] **Step 1: Write failing API tests**

Create tests for an authenticated user creating a task, reading it back, streaming SSE events, and rejecting unauthenticated access.

- [ ] **Step 2: Verify RED**

Run: `.\.venv\Scripts\python.exe -m pytest tests\test_agent_task_api.py -q`

Expected: failures because `/api/v1/agent/tasks` does not exist.

- [ ] **Step 3: Implement minimal task model, store, service, and API**

Create task and event dataclasses, in-memory store, service lifecycle, and FastAPI router.

- [ ] **Step 4: Verify GREEN**

Run: `.\.venv\Scripts\python.exe -m pytest tests\test_agent_task_api.py -q`

Expected: tests pass.

- [ ] **Step 5: Full verification**

Run backend tests, frontend lint, frontend build, and a secret-fragment scan.
