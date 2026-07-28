from __future__ import annotations

import sqlite3
from pathlib import Path

from app.compliance.schemas import ComplianceDocumentRecord, UserAgreementRecord, utc_now_iso


DEFAULT_DOCUMENTS = [
    ComplianceDocumentRecord(
        id="doc_terms_of_service",
        code="terms_of_service",
        title="用户服务协议",
        version="2026.07",
        content="说明 DataAgent 的账户使用、服务边界、用户责任与平台权利义务。",
    ),
    ComplianceDocumentRecord(
        id="doc_privacy_policy",
        code="privacy_policy",
        title="隐私政策",
        version="2026.07",
        content="说明个人信息、认证数据、偏好设置和使用数据的处理方式。",
    ),
    ComplianceDocumentRecord(
        id="doc_ai_analysis_disclaimer",
        code="ai_analysis_disclaimer",
        title="AI 分析免责声明",
        version="2026.07",
        content="AI 分析结果仅供辅助决策，不能替代专业、法律、医疗或投资建议。",
    ),
    ComplianceDocumentRecord(
        id="doc_data_security",
        code="data_security",
        title="数据安全与合规说明",
        version="2026.07",
        content="说明数据源访问、敏感信息保护、审计记录和合规使用要求。",
    ),
]


class SQLiteComplianceStore:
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
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS compliance_documents (
                    id TEXT PRIMARY KEY,
                    code TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    version TEXT NOT NULL,
                    content TEXT NOT NULL,
                    required INTEGER NOT NULL,
                    active INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS user_agreements (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    code TEXT NOT NULL,
                    version TEXT NOT NULL,
                    accepted_at TEXT NOT NULL,
                    UNIQUE(user_id, document_id, version)
                )
                """
            )
            for document in DEFAULT_DOCUMENTS:
                connection.execute(
                    """
                    INSERT OR IGNORE INTO compliance_documents (id, code, title, version, content, required, active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        document.id,
                        document.code,
                        document.title,
                        document.version,
                        document.content,
                        1 if document.required else 0,
                        1 if document.active else 0,
                        document.created_at,
                    ),
                )
            connection.commit()

    def list_documents(self) -> list[ComplianceDocumentRecord]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM compliance_documents WHERE active = 1 ORDER BY created_at ASC").fetchall()
        return [self._row_to_document(row) for row in rows]

    def get_document(self, document_id: str) -> ComplianceDocumentRecord | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM compliance_documents WHERE id = ? AND active = 1", (document_id,)).fetchone()
        return self._row_to_document(row) if row else None

    def accept(self, record: UserAgreementRecord) -> UserAgreementRecord:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO user_agreements (id, user_id, document_id, code, version, accepted_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (record.id, record.user_id, record.document_id, record.code, record.version, record.accepted_at),
            )
            row = connection.execute(
                """
                SELECT * FROM user_agreements
                WHERE user_id = ? AND document_id = ? AND version = ?
                """,
                (record.user_id, record.document_id, record.version),
            ).fetchone()
            connection.commit()
        return self._row_to_agreement(row)

    def list_agreements(self, user_id: str) -> list[UserAgreementRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM user_agreements WHERE user_id = ? ORDER BY accepted_at DESC",
                (user_id,),
            ).fetchall()
        return [self._row_to_agreement(row) for row in rows]

    def _row_to_document(self, row: sqlite3.Row) -> ComplianceDocumentRecord:
        return ComplianceDocumentRecord(
            id=row["id"],
            code=row["code"],
            title=row["title"],
            version=row["version"],
            content=row["content"],
            required=bool(row["required"]),
            active=bool(row["active"]),
            created_at=row["created_at"],
        )

    def _row_to_agreement(self, row: sqlite3.Row) -> UserAgreementRecord:
        return UserAgreementRecord(
            id=row["id"],
            user_id=row["user_id"],
            document_id=row["document_id"],
            code=row["code"],
            version=row["version"],
            accepted_at=row["accepted_at"],
        )


def agreement_id(*, user_id: str, document_id: str, version: str) -> str:
    safe_version = version.replace(".", "_")
    return f"agr_{user_id}_{document_id}_{safe_version}_{utc_now_iso()}"
