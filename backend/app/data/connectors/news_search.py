from __future__ import annotations

from app.data.connectors.online_base import OnlineSearchConnectorBase


class NewsSearchConnector(OnlineSearchConnectorBase):
    connector_type = "news_search"
    table_name = "news_search_results"
    provider_kind = "news_search"
