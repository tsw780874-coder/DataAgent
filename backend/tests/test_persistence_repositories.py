from pathlib import Path

from app.agent_tasks.schemas import AgentTask, AgentTaskEvent, AgentTaskStatus
from app.agent_tasks.store import SQLiteAgentTaskStore
from app.datasources.schemas import DataSourceRecord, DataSourceType
from app.datasources.store import SQLiteDataSourceStore


def test_sqlite_datasource_store_persists_records_across_instances(tmp_path: Path) -> None:
    database_path = str(tmp_path / "state.sqlite3")
    first_store = SQLiteDataSourceStore(database_path)
    record = DataSourceRecord(
        id="ds_persisted",
        name="Persisted SQLite",
        type=DataSourceType.SQLITE,
        owner_user_id="user-1",
        config={"database_path": str(tmp_path / "business.sqlite3")},
    )

    first_store.save(record)

    second_store = SQLiteDataSourceStore(database_path)
    loaded = second_store.get("ds_persisted")

    assert loaded == record
    assert second_store.list_for_user("user-1") == [record]
    assert second_store.list_for_user("user-2") == []
    assert second_store.list_for_user("user-2", include_all=True) == [record]


def test_sqlite_agent_task_store_persists_tasks_and_events_across_instances(tmp_path: Path) -> None:
    database_path = str(tmp_path / "state.sqlite3")
    first_store = SQLiteAgentTaskStore(database_path)
    task = AgentTask(
        id="task_persisted",
        user_id="user-1",
        question="Analyze real revenue",
        status=AgentTaskStatus.COMPLETED,
        domain="enterprise_operations",
        datasource_id="ds_persisted",
        result={"report": {"title": "Real report"}},
    )
    event = AgentTaskEvent(
        id="event_persisted",
        task_id=task.id,
        event=AgentTaskStatus.COMPLETED,
        node="agent_task_service",
        payload={"row_count": 4},
    )

    first_store.save_task(task)
    first_store.append_event(event)

    second_store = SQLiteAgentTaskStore(database_path)

    assert second_store.get_task("task_persisted") == task
    assert second_store.list_tasks() == [task]
    assert second_store.list_events("task_persisted") == [event]
