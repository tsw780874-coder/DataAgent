from __future__ import annotations

import json
from collections.abc import Iterator

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse

from app.agent_tasks.schemas import AgentTaskRead, CreateAgentTaskRequest
from app.agent_tasks.service import AgentTaskService
from app.api.dependencies import get_agent_task_service
from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/tasks", response_model=AgentTaskRead, status_code=status.HTTP_202_ACCEPTED)
async def create_agent_task(
    request: CreateAgentTaskRequest,
    current_user: UserRead = Depends(get_current_user),
    service: AgentTaskService = Depends(get_agent_task_service),
) -> AgentTaskRead:
    task = await service.create_task(
        user_id=current_user.id,
        question=request.question,
        domain=request.domain,
        datasource_id=request.datasource_id,
    )
    return task.to_read_model()


@router.get("/tasks", response_model=list[AgentTaskRead])
def list_agent_tasks(
    current_user: UserRead = Depends(get_current_user),
    service: AgentTaskService = Depends(get_agent_task_service),
) -> list[AgentTaskRead]:
    tasks = service.list_tasks(user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    return [task.to_read_model() for task in tasks]


@router.get("/tasks/{task_id}", response_model=AgentTaskRead)
def get_agent_task(
    task_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: AgentTaskService = Depends(get_agent_task_service),
) -> AgentTaskRead:
    task = service.get_task(task_id=task_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    return task.to_read_model()


@router.get("/tasks/{task_id}/events")
def stream_agent_task_events(
    task_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: AgentTaskService = Depends(get_agent_task_service),
) -> StreamingResponse:
    events = service.list_events(task_id=task_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")

    def event_iterator() -> Iterator[str]:
        for event in events:
            yield f"event: {event.event.value}\n"
            yield f"data: {json.dumps(event.to_dict(), ensure_ascii=False)}\n\n"

    return StreamingResponse(event_iterator(), media_type="text/event-stream")
