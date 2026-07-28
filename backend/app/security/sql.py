from __future__ import annotations

import json
import re
import sqlite3
from contextlib import closing
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.data_analysis.schema import DataSourceSchema


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class SqlPlanAudit:
    original_sql: str
    sanitized_sql: str
    allowed: bool
    read_only: bool
    requires_review: bool
    tables: list[str] = field(default_factory=list)
    columns: list[str] = field(default_factory=list)
    sensitive_columns: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SqlPlanAuditRecord:
    id: str
    user_id: str
    datasource_id: str
    question: str
    audit: SqlPlanAudit
    created_at: str = field(default_factory=utc_now_iso)


class SqlPlanAuditor:
    forbidden_keywords = {
        "insert",
        "update",
        "delete",
        "drop",
        "alter",
        "create",
        "attach",
        "detach",
        "replace",
        "truncate",
        "pragma",
        "vacuum",
    }
    system_table_prefixes = ("sqlite_", "pg_", "information_schema", "sys.")
    sensitive_markers = ("password", "secret", "token", "api_key", "email", "phone", "mobile", "身份证", "id_card")

    def audit(self, *, sql: str, schema: DataSourceSchema, max_limit: int = 1000) -> SqlPlanAudit:
        original_sql = sql.strip()
        violations: list[str] = []
        tables: list[str] = []
        columns: list[str] = []

        if not original_sql.lower().startswith("select"):
            violations.append("Only SELECT queries are allowed")
        if ";" in original_sql.rstrip(";"):
            violations.append("Multiple SQL statements are not allowed")

        tokens = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", original_sql.lower())
        for token in tokens:
            if token in self.forbidden_keywords:
                violations.append(f"Forbidden SQL keyword: {token}")

        parsed = self._parse_select(original_sql)
        if parsed is None:
            if not violations:
                violations.append("Unsupported SQL shape")
        else:
            tables = [parsed["table"]]
            columns = parsed["columns"]
            violations.extend(self._validate_tables(tables, schema))
            violations.extend(self._validate_columns(columns, tables[0], schema))

        sensitive_columns = [column for column in columns if self._is_sensitive_column(column)]
        for column in sensitive_columns:
            violations.append(f"Sensitive column requires masking: {column}")

        sanitized_sql = self._inject_or_cap_limit(original_sql, max_limit=max_limit)
        read_only = not any(
            violation.startswith("Only SELECT")
            or violation.startswith("Forbidden SQL keyword")
            or violation.startswith("Multiple SQL")
            for violation in violations
        )
        return SqlPlanAudit(
            original_sql=original_sql,
            sanitized_sql=sanitized_sql,
            allowed=len(violations) == 0,
            read_only=read_only,
            requires_review=True,
            tables=tables,
            columns=columns,
            sensitive_columns=sensitive_columns,
            violations=violations,
        )

    def assert_allowed(self, *, sql: str, schema: DataSourceSchema) -> SqlPlanAudit:
        audit = self.audit(sql=sql, schema=schema)
        if not audit.allowed:
            raise ValueError("; ".join(audit.violations))
        return audit

    def _parse_select(self, sql: str) -> dict[str, list[str] | str] | None:
        normalized = " ".join(sql.strip().rstrip(";").split())
        pattern = re.compile(
            r'^select\s+(?P<select>.+?)\s+from\s+(?P<table>"?[\w.]+"?)(?:\s+where\s+.+?)?(?:\s+order\s+by\s+.+?)?(?:\s+limit\s+\d+)?$',
            re.IGNORECASE,
        )
        match = pattern.match(normalized)
        if not match:
            return None
        table = self._normalize_identifier(str(match.group("table")))
        select_part = str(match.group("select"))
        if "*" in select_part:
            return {"table": table, "columns": ["*"]}
        columns = [self._source_column(expression) for expression in select_part.split(",")]
        return {"table": table, "columns": [column for column in columns if column]}

    def _source_column(self, expression: str) -> str:
        cleaned = expression.strip()
        cleaned = re.split(r"\s+as\s+", cleaned, flags=re.IGNORECASE)[0]
        cleaned = cleaned.split(".")[-1]
        return self._normalize_identifier(cleaned)

    def _normalize_identifier(self, value: str) -> str:
        return value.strip().strip('"').strip("'").strip("`")

    def _validate_tables(self, tables: list[str], schema: DataSourceSchema) -> list[str]:
        allowed_tables = {table.name for table in schema.tables}
        violations = []
        for table in tables:
            lowered = table.lower()
            if lowered.startswith(self.system_table_prefixes):
                violations.append(f"System table access is not allowed: {table}")
            if "." in table:
                violations.append(f"Cross-database or schema-qualified table access is not allowed: {table}")
            if table not in allowed_tables:
                violations.append(f"Table is not in whitelist: {table}")
        return violations

    def _validate_columns(self, columns: list[str], table_name: str, schema: DataSourceSchema) -> list[str]:
        if columns == ["*"]:
            return ["SELECT * is not allowed; explicit column whitelist is required"]
        table = next((item for item in schema.tables if item.name == table_name), None)
        allowed_columns = {column.name for column in table.columns} if table else set()
        return [f"Column is not in whitelist: {column}" for column in columns if column not in allowed_columns]

    def _is_sensitive_column(self, column: str) -> bool:
        lowered = column.lower()
        return any(marker in lowered for marker in self.sensitive_markers)

    def _inject_or_cap_limit(self, sql: str, *, max_limit: int) -> str:
        stripped = sql.strip().rstrip(";")
        match = re.search(r"\blimit\s+(\d+)\s*$", stripped, flags=re.IGNORECASE)
        if not match:
            return f"{stripped} LIMIT {max_limit}"
        current_limit = int(match.group(1))
        if current_limit <= max_limit:
            return stripped
        return re.sub(r"\blimit\s+\d+\s*$", f"LIMIT {max_limit}", stripped, flags=re.IGNORECASE)


class SqlPlanAuditStore:
    def __init__(self, database_path: str) -> None:
        self.database_path = database_path
        if database_path != ":memory:":
            Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with closing(self._connect()) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS sql_plan_audits (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    datasource_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    audit_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.commit()

    def save(self, *, user_id: str, datasource_id: str, question: str, audit: SqlPlanAudit) -> SqlPlanAuditRecord:
        record = SqlPlanAuditRecord(
            id=f"sql_audit_{uuid4().hex}",
            user_id=user_id,
            datasource_id=datasource_id,
            question=question,
            audit=audit,
        )
        with closing(self._connect()) as connection:
            connection.execute(
                """
                INSERT INTO sql_plan_audits (id, user_id, datasource_id, question, audit_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.user_id,
                    record.datasource_id,
                    record.question,
                    json.dumps(asdict(record.audit), ensure_ascii=False),
                    record.created_at,
                ),
            )
            connection.commit()
        return record

    def get(self, audit_id: str) -> SqlPlanAuditRecord | None:
        with closing(self._connect()) as connection:
            row = connection.execute("SELECT * FROM sql_plan_audits WHERE id = ?", (audit_id,)).fetchone()
        if row is None:
            return None
        return self._row_to_record(row)

    def list_for_user(self, *, user_id: str, is_admin: bool) -> list[SqlPlanAuditRecord]:
        with closing(self._connect()) as connection:
            if is_admin:
                rows = connection.execute(
                    "SELECT * FROM sql_plan_audits ORDER BY created_at DESC"
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM sql_plan_audits WHERE user_id = ? ORDER BY created_at DESC",
                    (user_id,),
                ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def _row_to_record(self, row: sqlite3.Row) -> SqlPlanAuditRecord:
        return SqlPlanAuditRecord(
            id=row["id"],
            user_id=row["user_id"],
            datasource_id=row["datasource_id"],
            question=row["question"],
            audit=SqlPlanAudit(**json.loads(row["audit_json"])),
            created_at=row["created_at"],
        )
