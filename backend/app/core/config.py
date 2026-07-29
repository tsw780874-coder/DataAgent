from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    app_name: str = "DataAgent API"
    app_version: str = "0.1.0"
    service_name: str = "DataAgent Backend"
    api_v1_prefix: str = "/api/v1"
    environment: str = "local"
    debug: bool = False
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_database: str = "dataagent"
    postgres_user: str = "dataagent"
    postgres_password: str = ""
    postgres_sslmode: str | None = None
    duckdb_path: str = ":memory:"
    redis_url: str = "redis://localhost:6379/0"
    app_state_database_path: str = str(Path("data") / "dataagent_state.sqlite3")
    file_import_allowed_roots: str = ",".join(
        [
            str(PROJECT_ROOT / "data"),
            str(PROJECT_ROOT.parent.parent / "Data"),
        ]
    )
    deepseek_api_key: str = ""
    groq_api_key: str = ""
    qwen_api_key: str = ""
    glm_api_key: str = ""
    glm_base_url: str = "https://open.bigmodel.cn/api/paas/v4"
    online_search_provider: str = "tavily"
    tavily_api_key: str = ""
    brave_search_api_key: str = ""
    baidu_qianfan_search_api_key: str = ""
    tianapi_hot_rank_api_key: str = ""
    alapi_hot_rank_api_key: str = ""
    online_search_timeout_seconds: float = 10
    external_provider_config_dir: str = str(BACKEND_ROOT / "app" / "external_providers" / "configs")
    freeapi_apihz_id: str = ""
    freeapi_baidu_finance_key: str = ""
    mxnzp_app_id: str = ""
    mxnzp_app_secret: str = ""
    medical_graph_api_key: str = ""
    seniverse_life_api_key: str = ""
    university_api_key: str = ""
    freeapi_stock_query_key: str = ""
    freeapi_fund_appkey: str = ""
    web_links_id: str = ""
    web_links_key: str = ""
    baidu_ocr_app_id: str = ""
    baidu_ocr_api_key: str = ""
    baidu_ocr_secret_key: str = ""
    milvus_uri: str = "http://localhost:19530"
    milvus_token: str = ""
    milvus_database: str = "default"
    milvus_timeout_seconds: float = 5.0
    milvus_collection_prefix: str = "dataagent"
    milvus_use_lite: bool = False
    embedding_dimension: int = 512
    embedding_provider: str = "deterministic"
    use_agent_runtime: bool = False
    allow_mock_transport: bool = False
    auth_database_path: str = str(Path("data") / "dataagent_auth.sqlite3")
    jwt_secret: str = "change-this-local-development-secret"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14
    bootstrap_admin_username: str = ""
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_ROOT / ".env", ".env"),
        env_prefix="DATAAGENT_",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
