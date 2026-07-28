from fastapi import APIRouter

from app.api.v1.agent import router as agent_router
from app.api.v1.auth import router as auth_router
from app.api.v1.chat import router as chat_router
from app.api.v1.compliance import router as compliance_router
from app.api.v1.data_assets import router as data_assets_router
from app.api.v1.data_intelligence import router as data_intelligence_router
from app.api.v1.datasources import router as datasources_router
from app.api.v1.domains import router as domains_router
from app.api.v1.evaluation import router as evaluation_router
from app.api.v1.external_providers import router as external_providers_router
from app.api.v1.health import router as health_router
from app.api.v1.memory import router as memory_router
from app.api.v1.models import router as models_router
from app.api.v1.online_search import router as online_search_router
from app.api.v1.rag import router as rag_router
from app.api.v1.reports import router as reports_router
from app.api.v1.trace import router as trace_router
from app.api.v1.universal_analysis import router as universal_analysis_router
from app.api.v1.users import router as users_router
from app.api.v1.vector_store import router as vector_store_router

api_v1_router = APIRouter()
api_v1_router.include_router(agent_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(chat_router)
api_v1_router.include_router(compliance_router)
api_v1_router.include_router(data_assets_router)
api_v1_router.include_router(data_intelligence_router)
api_v1_router.include_router(datasources_router)
api_v1_router.include_router(domains_router)
api_v1_router.include_router(evaluation_router)
api_v1_router.include_router(external_providers_router)
api_v1_router.include_router(health_router)
api_v1_router.include_router(memory_router)
api_v1_router.include_router(models_router)
api_v1_router.include_router(online_search_router)
api_v1_router.include_router(rag_router)
api_v1_router.include_router(reports_router)
api_v1_router.include_router(trace_router)
api_v1_router.include_router(universal_analysis_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(vector_store_router)
