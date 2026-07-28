from __future__ import annotations

from app.data.connectors.online_base import OnlineSearchConnectorBase


class WebSearchConnector(OnlineSearchConnectorBase):
    connector_type = "web_search"
    table_name = "online_search_results"
    provider_kind = "web_search"
