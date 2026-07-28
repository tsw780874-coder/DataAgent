from __future__ import annotations

from fastapi import HTTPException, status

from app.agent_tasks.schemas import AgentTask, AgentTaskStatus
from app.agent_tasks.service import AgentTaskService
from app.reports.schemas import ReportRead, ReportSectionRead


class ReportService:
    def __init__(self, *, agent_task_service: AgentTaskService) -> None:
        self._agent_task_service = agent_task_service

    def list_reports(self, *, user_id: str, is_admin: bool) -> list[ReportRead]:
        tasks = self._agent_task_service.list_tasks(user_id=user_id, is_admin=is_admin)
        reports = [self._task_to_report(task) for task in tasks if self._has_report(task)]
        return sorted(reports, key=lambda report: report.updated_at, reverse=True)

    def get_report(self, *, report_id: str, user_id: str, is_admin: bool) -> ReportRead:
        task_id = self._task_id_from_report_id(report_id)
        task = self._agent_task_service.get_task(task_id=task_id, user_id=user_id, is_admin=is_admin)
        if not self._has_report(task):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
        return self._task_to_report(task)

    def export_markdown(self, *, report_id: str, user_id: str, is_admin: bool) -> str:
        report = self.get_report(report_id=report_id, user_id=user_id, is_admin=is_admin)
        sections = "\n\n".join(f"## {section.heading}\n\n{section.body}" for section in report.sections)
        return (
            f"# {report.title}\n\n"
            f"任务 ID：`{report.task_id}`\n\n"
            f"问题：{report.question}\n\n"
            f"数据源：{report.datasource_id or '未指定'}\n\n"
            f"## 摘要\n\n{report.summary}\n\n"
            f"{sections}\n"
        )

    def _has_report(self, task: AgentTask) -> bool:
        if task.status != AgentTaskStatus.COMPLETED:
            return False
        result = task.result or {}
        # Legacy format: {"report": {"title": ..., "summary": ..., "sections": [...]}}
        if result.get("report"):
            return True
        # AgentRuntime format: {"report_title": ..., "report_summary": ..., "content": ...}
        return bool(result.get("report_title"))

    def _task_to_report(self, task: AgentTask) -> ReportRead:
        result = task.result or {}
        report = result.get("report")
        if report:
            # Legacy format
            title = str(report.get("title", ""))
            summary = str(report.get("summary", ""))
            sections_raw = report.get("sections", [])
        else:
            # AgentRuntime format
            title = str(result.get("report_title", ""))
            summary = str(result.get("report_summary", ""))
            sections_raw = result.get("report_sections", [])
        sections = [
            ReportSectionRead(
                heading=str(section.get("heading", "")),
                body=str(section.get("body", "")),
            )
            for section in sections_raw
        ]
        return ReportRead(
            id=f"rpt_{task.id}",
            task_id=task.id,
            user_id=task.user_id,
            title=title,
            summary=summary,
            sections=sections,
            question=task.question,
            datasource_id=task.datasource_id,
            created_at=task.created_at,
            updated_at=task.updated_at,
            metadata={
                "domain": task.domain,
                "row_count": result.get("row_count"),
                "sql": result.get("sql"),
            },
        )

    def _task_id_from_report_id(self, report_id: str) -> str:
        if not report_id.startswith("rpt_task_"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
        return report_id.removeprefix("rpt_")
