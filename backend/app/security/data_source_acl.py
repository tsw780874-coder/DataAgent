"""Per-user data source access control."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DataSourceAccess:
    user_id: str
    datasource_id: str
    can_read: bool = True
    can_query: bool = True


class DataSourceAccessControl:
    """Enforces that users can only query their own registered data sources."""

    def __init__(self, grants: list[DataSourceAccess] | None = None) -> None:
        self._grants: dict[tuple[str, str], DataSourceAccess] = {}
        for grant in grants or []:
            self._grants[(grant.user_id, grant.datasource_id)] = grant

    def grant(self, user_id: str, datasource_id: str) -> None:
        self._grants[(user_id, datasource_id)] = DataSourceAccess(
            user_id=user_id, datasource_id=datasource_id
        )

    def revoke(self, user_id: str, datasource_id: str) -> None:
        self._grants.pop((user_id, datasource_id), None)

    def can_access(self, user_id: str, datasource_id: str) -> bool:
        grant = self._grants.get((user_id, datasource_id))
        return grant is not None and grant.can_read

    def can_query(self, user_id: str, datasource_id: str) -> bool:
        grant = self._grants.get((user_id, datasource_id))
        return grant is not None and grant.can_query
