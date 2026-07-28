from typing import Any

from pydantic import BaseModel


class ReportSectionRead(BaseModel):
    heading: str
    body: str


class ReportRead(BaseModel):
    id: str
    task_id: str
    user_id: str
    title: str
    summary: str
    sections: list[ReportSectionRead]
    question: str
    datasource_id: str | None = None
    format: str = "Markdown"
    created_at: str
    updated_at: str
    metadata: dict[str, Any] = {}
