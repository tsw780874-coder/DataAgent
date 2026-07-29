from functools import lru_cache

from fastapi import Depends

from app.agent_tasks.service import AgentTaskService
from app.agent_tasks.store import SQLiteAgentTaskStore
from app.core.config import Settings, get_settings
from app.datasources.service import DataSourceService
from app.datasources.store import SQLiteDataSourceStore
from app.reports.service import ReportService
from app.security.audit_log import AuditLogChain
from app.security.data_source_acl import DataSourceAccessControl
from app.security.file_whitelist import FilePathWhitelist


_service_cache: dict[str, tuple[DataSourceService, AgentTaskService, ReportService]] = {}


def _services_for(settings: Settings) -> tuple[DataSourceService, AgentTaskService, ReportService]:
    cache_key = settings.app_state_database_path
    if cache_key not in _service_cache:
        datasource_service = DataSourceService(store=SQLiteDataSourceStore(settings.app_state_database_path))
        agent_task_service = AgentTaskService(
            store=SQLiteAgentTaskStore(settings.app_state_database_path),
            datasource_service=datasource_service,
        )
        report_service = ReportService(agent_task_service=agent_task_service)
        _service_cache[cache_key] = (datasource_service, agent_task_service, report_service)
    return _service_cache[cache_key]


def get_datasource_service(settings: Settings = Depends(get_settings)) -> DataSourceService:
    return _services_for(settings)[0]


def get_agent_task_service(settings: Settings = Depends(get_settings)) -> AgentTaskService:
    return _services_for(settings)[1]


def get_report_service(settings: Settings = Depends(get_settings)) -> ReportService:
    return _services_for(settings)[2]


# ── Security modules ────────────────────────────────────────────────

@lru_cache
def _get_audit_log() -> AuditLogChain:
    return AuditLogChain()


@lru_cache
def _get_access_control() -> DataSourceAccessControl:
    return DataSourceAccessControl()


@lru_cache
def _get_file_whitelist(allowed_roots: str) -> FilePathWhitelist:
    roots = [item.strip() for item in allowed_roots.split(",") if item.strip()]
    return FilePathWhitelist(roots)


def get_audit_log() -> AuditLogChain:
    """Tamper-evident audit log (singleton per process)."""
    return _get_audit_log()


def get_access_control() -> DataSourceAccessControl:
    """Per-user data source access control (singleton per process)."""
    return _get_access_control()


def get_file_whitelist(settings: Settings = Depends(get_settings)) -> FilePathWhitelist:
    """File path whitelist for data source access (singleton per process)."""
    return _get_file_whitelist(settings.file_import_allowed_roots)
