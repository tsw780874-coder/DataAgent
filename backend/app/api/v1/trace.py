from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends

from app.agent_tasks.schemas import AgentTask, AgentTaskEvent
from app.agent_tasks.service import AgentTaskService
from app.api.dependencies import get_agent_task_service
from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.observability.trace import InMemoryTraceStore

router = APIRouter(tags=["trace"])

_trace_store = InMemoryTraceStore()


def get_trace_store() -> InMemoryTraceStore:
    """Legacy dependency kept for low-level trace recorder tests.

    Runtime Trace API no longer reads this in-memory store. Production trace is
    derived from persisted AgentTask and AgentTaskEvent records.
    """

    return _trace_store


@router.get("/trace/{task_id}")
def get_trace(
    task_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: AgentTaskService = Depends(get_agent_task_service),
) -> dict[str, Any]:
    task = service.get_task(task_id=task_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    events = service.list_events(task_id=task_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    return build_persisted_trace(task=task, events=events)


def build_persisted_trace(*, task: AgentTask, events: list[AgentTaskEvent]) -> dict[str, Any]:
    result = task.result or {}
    plan = _first_non_empty(
        result.get("plan"),
        _event_payload(events, node="planner_agent", event="planning"),
        {},
    )

    return {
        "task_id": task.id,
        "user_id": task.user_id,
        "user_input": task.question,
        "status": task.status.value,
        "domain": task.domain,
        "datasource_id": task.datasource_id,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
        "duration_ms": _duration_ms(task.created_at, task.updated_at),
        "error": task.error,
        "plan": plan,
        "sql": result.get("sql"),
        "sql_plan": result.get("sql_plan"),
        "analysis": result.get("analysis"),
        "chart": result.get("chart"),
        "report": result.get("report"),
        "row_count": result.get("row_count"),
        "events": [event.to_dict() for event in events],
        "tool_calls": [_event_to_tool_call(event) for event in events if _is_tool_event(event)],
        "model_calls": [],
        "token_usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
    }


def _event_to_tool_call(event: AgentTaskEvent) -> dict[str, Any]:
    return {
        "id": event.id,
        "task_id": event.task_id,
        "node": event.node,
        "tool_name": event.node,
        "event": event.event.value,
        "parameters": event.payload,
        "result": event.payload,
        "created_at": event.created_at,
    }


def _is_tool_event(event: AgentTaskEvent) -> bool:
    return event.node.endswith("_tool") or event.node in {"sql_tool", "chart_tool", "python_analysis_tool"}


def _event_payload(events: list[AgentTaskEvent], *, node: str, event: str) -> dict[str, Any] | None:
    for item in events:
        if item.node == node and item.event.value == event:
            return item.payload
    return None


def _first_non_empty(*values: Any) -> Any:
    for value in values:
        if value:
            return value
    return None


def _duration_ms(started_at: str, finished_at: str) -> int:
    try:
        started = datetime.fromisoformat(started_at)
        finished = datetime.fromisoformat(finished_at)
    except ValueError:
        return 0
    return max(0, int((finished - started).total_seconds() * 1000))
