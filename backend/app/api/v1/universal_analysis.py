from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.analysis import AnalysisSkillEngine
from app.api.dependencies import get_datasource_service
from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.core.config import BACKEND_ROOT, Settings, get_settings
from app.data.connectors import DataRetrievalRequest, DataSourceCandidate, DataConnectorRegistry
from app.data_analysis.nlu import NaturalLanguageUnderstanding
from app.data_analysis.text_to_sql import TextToSQLTranslator
from app.data_intelligence import DataIntelligenceService, DataSourceRegistry, RetrievalRouter
from app.data_requirements import DataRequirementPlanner
from app.datasources.service import DataSourceService
from app.domain.mapping import legacy_data_domain as _legacy_data_domain
from app.external_providers import ExternalProviderRegistry
from app.online_search import OnlineSearchService, SQLiteOnlineSearchStore
from app.rag import RagSearchService
from app.semantic import SemanticLayer
from app.security.sql import SqlPlanAuditStore, SqlPlanAuditor
from app.universal_analysis import UniversalAnalysisOrchestrator, UniversalAnalysisRequest
from app.universal_analysis.online_search import (
    citations_from_frame,
    online_search_report,
    online_source_chart,
    summarize_online_sources,
)
from app.workflow_templates import WorkflowTemplateRegistry
from app.vector_store import CollectionName, MilvusConnectionConfig, MilvusVectorStore, build_default_collection_specs

router = APIRouter(prefix="/universal-analysis", tags=["universal-analysis"])


class RunUniversalAnalysisRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    datasource_id: str | None = Field(default=None, min_length=1, max_length=128)
    sql: str | None = Field(default=None, min_length=1, max_length=10000)
    table_name: str | None = Field(default=None, min_length=1, max_length=128)
    metric_column: str = Field(default="metric", min_length=1, max_length=128)
    time_column: str | None = Field(default=None, min_length=1, max_length=128)
    dimension_column: str | None = Field(default=None, min_length=1, max_length=128)
    limit: int = Field(default=100, ge=1, le=1000)
    allow_online_search: bool = False
    online_search_config: dict[str, Any] = Field(default_factory=dict)


class CreateUniversalSqlPlanRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    datasource_id: str = Field(min_length=1, max_length=128)


class PlanDataRequirementsRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@router.get("/templates")
def list_workflow_templates(_: UserRead = Depends(get_current_user)) -> list[dict[str, Any]]:
    registry = WorkflowTemplateRegistry.from_default_templates()
    return [_to_plain(template) for template in registry.list_templates()]


@router.get("/capabilities")
def list_universal_analysis_capabilities(_: UserRead = Depends(get_current_user)) -> dict[str, Any]:
    analysis_engine = AnalysisSkillEngine.with_default_skills()
    connector_registry = DataConnectorRegistry.with_default_connectors()
    template_registry = WorkflowTemplateRegistry.from_default_templates()
    return {
        "analysis_skills": analysis_engine.list_skill_names(),
        "data_connectors": connector_registry.list_connector_types(),
        "planning_capabilities": ["data_requirement_planning"],
        "workflow_templates": [template.template_name for template in template_registry.list_templates()],
    }


@router.post("/data-requirements")
def plan_data_requirements(
    request: PlanDataRequirementsRequest,
    _: UserRead = Depends(get_current_user),
) -> dict[str, Any]:
    plan = DataRequirementPlanner.with_default_components().plan(request.question)
    return _to_plain(plan)


@router.get("/sql-audits")
def list_sql_plan_audits(
    current_user: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    store = SqlPlanAuditStore(settings.app_state_database_path)
    records = store.list_for_user(user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    return [_to_plain(record) for record in records]


@router.get("/sql-audits/{audit_id}")
def get_sql_plan_audit(
    audit_id: str,
    current_user: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    record = SqlPlanAuditStore(settings.app_state_database_path).get(audit_id)
    if record is None or (record.user_id != current_user.id and current_user.role != "ADMIN"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SQL plan audit not found")
    return _to_plain(record)


@router.post("/sql-plan")
async def create_universal_sql_plan(
    request: CreateUniversalSqlPlanRequest,
    current_user: UserRead = Depends(get_current_user),
    datasource_service: DataSourceService = Depends(get_datasource_service),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    record = datasource_service.get(
        datasource_id=request.datasource_id,
        user_id=current_user.id,
        is_admin=current_user.role == "ADMIN",
    )
    datasource = datasource_service.runtime_datasource(
        datasource_id=record.id,
        user_id=current_user.id,
        is_admin=current_user.role == "ADMIN",
    )
    schema = await datasource.inspect_schema()
    domain_intent = UniversalAnalysisOrchestrator.with_default_components().domain_router.route(request.question)
    legacy_domain = _legacy_data_domain(domain_intent.domain)
    semantic = SemanticLayer.from_directory(str(BACKEND_ROOT / "app" / "semantic"))
    semantic_context = semantic.context_for_domain(legacy_domain.value)
    query_intent = NaturalLanguageUnderstanding().parse(request.question, legacy_domain)
    sql_plan = TextToSQLTranslator().translate(
        query_intent,
        schema,
        semantic_context=semantic_context,
    )
    audit = SqlPlanAuditor().assert_allowed(sql=sql_plan.sql, schema=schema)
    audit_record = SqlPlanAuditStore(settings.app_state_database_path).save(
        user_id=current_user.id,
        datasource_id=record.id,
        question=request.question,
        audit=audit,
    )
    return {
        "audit_id": audit_record.id,
        "requires_review": True,
        "read_only": audit.read_only,
        "audit": _to_plain(audit),
        "domain_intent": _to_plain(domain_intent),
        "sql_plan": {**_to_plain(sql_plan), "sql": audit.sanitized_sql},
        "semantic_context": {
            "domain": legacy_domain.value,
            "metric_count": len(semantic_context.get("metrics", {})),
            "business_rule_count": len(semantic_context.get("business_rules", [])),
        },
        "execution_request": {
            "question": request.question,
            "datasource_id": record.id,
            "sql": audit.sanitized_sql,
            "metric_column": sql_plan.execution_metric_alias,
            "time_column": "date" if sql_plan.date_column else None,
            "dimension_column": None,
        },
    }


@router.post("/run")
async def run_universal_analysis(
    request: RunUniversalAnalysisRequest,
    current_user: UserRead = Depends(get_current_user),
    datasource_service: DataSourceService = Depends(get_datasource_service),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    if request.allow_online_search and not request.datasource_id:
        return await _run_online_search_analysis(request, current_user=current_user, settings=settings)

    if not request.datasource_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="datasource_id is required unless allow_online_search is true")

    record = datasource_service.get(
        datasource_id=request.datasource_id,
        user_id=current_user.id,
        is_admin=current_user.role == "ADMIN",
    )
    candidate = DataSourceCandidate.from_datasource_record(record)
    try:
        if request.sql:
            datasource = datasource_service.runtime_datasource(
                datasource_id=record.id,
                user_id=current_user.id,
                is_admin=current_user.role == "ADMIN",
            )
            schema = await datasource.inspect_schema()
            audit = SqlPlanAuditor().assert_allowed(sql=request.sql, schema=schema)
            sql = audit.sanitized_sql
        else:
            sql = request.sql
        retrieval_request = DataRetrievalRequest(
            sql=sql,
            table_name=request.table_name,
            limit=request.limit,
        )
        result = await UniversalAnalysisOrchestrator.with_default_components().run(
            UniversalAnalysisRequest(
                question=request.question,
                data_sources=[candidate],
                retrieval_request=retrieval_request,
                metric_column=request.metric_column,
                time_column=request.time_column,
                dimension_column=request.dimension_column,
            )
        )
    except NotImplementedError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    return _serialize_universal_result(result)


@router.post("/run/stream")
async def stream_universal_analysis(
    request: RunUniversalAnalysisRequest,
    current_user: UserRead = Depends(get_current_user),
    datasource_service: DataSourceService = Depends(get_datasource_service),
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    """Run universal analysis with SSE progress events.

    Events: ``domain_routed`` → ``data_retrieved`` → ``analysis_complete`` → ``result``
    """
    async def event_generator():
        try:
            async for event in _run_universal_analysis_events(
                request=request,
                current_user=current_user,
                datasource_service=datasource_service,
                settings=settings,
            ):
                yield event
        except HTTPException as exc:
            yield _sse_event("error", {"message": str(exc.detail), "status": exc.status_code})
        except (NotImplementedError, ValueError) as exc:
            yield _sse_event("error", {"message": str(exc)})

    return StreamingResponse(event_generator(), media_type="text/event-stream")


async def _run_universal_analysis_events(
    *,
    request: RunUniversalAnalysisRequest,
    current_user: UserRead,
    datasource_service: DataSourceService,
    settings: Settings,
):
    domain_intent = UniversalAnalysisOrchestrator.with_default_components().domain_router.route(request.question)
    yield _sse_event(
        "domain_routed",
        {
            "domain": domain_intent.domain,
            "intent": getattr(domain_intent, "intent", "unknown"),
        },
    )

    if request.allow_online_search and not request.datasource_id:
        result = await _run_online_search_analysis(request, current_user=current_user, settings=settings)
    else:
        if not request.datasource_id:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="datasource_id is required")

        record = datasource_service.get(
            datasource_id=request.datasource_id,
            user_id=current_user.id,
            is_admin=current_user.role == "ADMIN",
        )
        candidate = DataSourceCandidate.from_datasource_record(record)
        if request.sql:
            datasource = datasource_service.runtime_datasource(
                datasource_id=record.id,
                user_id=current_user.id,
                is_admin=current_user.role == "ADMIN",
            )
            schema = await datasource.inspect_schema()
            audit = SqlPlanAuditor().assert_allowed(sql=request.sql, schema=schema)
            sql = audit.sanitized_sql
        else:
            sql = request.sql
        retrieval_request = DataRetrievalRequest(sql=sql, table_name=request.table_name, limit=request.limit)

        yield _sse_event(
            "data_retrieved",
            {
                "source_id": candidate.source_id,
                "connector_type": candidate.connector_type,
            },
        )

        result = await UniversalAnalysisOrchestrator.with_default_components().run(
            UniversalAnalysisRequest(
                question=request.question,
                data_sources=[candidate],
                retrieval_request=retrieval_request,
                metric_column=request.metric_column,
                time_column=request.time_column,
                dimension_column=request.dimension_column,
            )
        )
        yield _sse_event(
            "analysis_complete",
            {
                "row_count": result.data.row_count,
                "skills_used": [getattr(item, "skill_name", "unknown") for item in result.analysis_results],
            },
        )

    yield _sse_event("result", _serialize_universal_result(result))


def _serialize_universal_result(result: Any) -> dict[str, Any]:
    if isinstance(result, dict):
        return result
    return {
        "question": result.question,
        "domain_intent": _to_plain(result.domain_intent),
        "workflow_template": _to_plain(result.workflow_template),
        "selected_data_source": {
            "source_id": result.selected_data_source.source_id,
            "connector_type": result.selected_data_source.connector_type,
            "reason": result.selected_data_source.reason,
        },
        "data": {
            "source_id": result.data.source_id,
            "connector_type": result.data.connector_type,
            "query": result.data.query,
            "row_count": result.data.row_count,
        },
        "analysis_results": [_to_plain(item) for item in result.analysis_results],
        "chart": _to_plain(result.chart),
        "report": _to_plain(result.report),
        "trace": _to_plain(result.trace),
    }


def _sse_event(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(_to_plain(data), ensure_ascii=False)}\n\n"


async def _run_online_search_analysis(request: RunUniversalAnalysisRequest, current_user: UserRead, settings: Settings) -> dict[str, Any]:
    online_search_service = OnlineSearchService(
        settings=settings,
        store=SQLiteOnlineSearchStore(settings.app_state_database_path),
    )
    config = online_search_service.runtime_config(current_user.id, request.online_search_config)
    config = _online_search_config(settings, config)
    intelligence_config = config if _has_online_search_provider(config) else None
    domain_intent = UniversalAnalysisOrchestrator.with_default_components().domain_router.route(request.question)
    try:
        intelligence = await DataIntelligenceService(
            registry=DataSourceRegistry(
                external_provider_registry=ExternalProviderRegistry.from_directory(
                    Path(settings.external_provider_config_dir)
                ),
            ),
            retrieval_router=RetrievalRouter(
                rag_search_service=RagSearchService(
                    vector_store=MilvusVectorStore(
                        MilvusConnectionConfig(
                            uri=settings.milvus_uri,
                            token=settings.milvus_token,
                            database=settings.milvus_database,
                            timeout_seconds=settings.milvus_timeout_seconds,
                            use_lite=settings.milvus_use_lite,
                        )
                    ),
                    collection_name=_rag_collection_name(settings),
                    embedding_dimension=settings.embedding_dimension,
                    embedding_provider=settings.embedding_provider,
                )
            ),
        ).run(
            question=request.question,
            domain_intent=domain_intent,
            online_search_config=intelligence_config,
            allow_rag=True,
            rag_config={"top_k": 5},
        )
        if not intelligence.fused_data:
            first_failure = intelligence.retrieval.failures[0].error if intelligence.retrieval.failures else "No retrievable data"
            raise NotImplementedError(first_failure)
        data = type("HybridRetrievalData", (), {
            "source_id": "hybrid_retrieval",
            "connector_type": "hybrid_retrieval",
            "query": request.question,
            "row_count": intelligence.fused_data.row_count,
            "frame": intelligence.fused_data.frame,
        })()
    except NotImplementedError as exc:
        provider = str(intelligence_config.get("provider") or "auto") if intelligence_config else "external_providers"
        online_search_service.log_call(
            user_id=current_user.id,
            provider=provider,
            query=request.question,
            ok=False,
            error=str(exc),
        )
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc)) from exc
    except ValueError as exc:
        provider = str(intelligence_config.get("provider") or "auto") if intelligence_config else "external_providers"
        online_search_service.log_call(
            user_id=current_user.id,
            provider=provider,
            query=request.question,
            ok=False,
            error=str(exc),
        )
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    analysis_result = summarize_online_sources(data.frame)
    chart = online_source_chart(data.frame)
    report = online_search_report(question=request.question, frame=data.frame, analysis=analysis_result)
    citations = _dedupe_citations(citations_from_frame(data.frame))
    provider_name = str(intelligence_config.get("provider") or "auto") if intelligence_config else "external_providers"
    online_search_service.log_call(
        user_id=current_user.id,
        provider=provider_name,
        query=request.question,
        ok=True,
        result_count=data.row_count,
    )

    return {
        "question": request.question,
        "domain_intent": _to_plain(domain_intent),
        "workflow_template": {
            "template_name": "online_search_analysis",
            "description": "在线搜索来源约束分析流程",
            "intent": domain_intent.intent,
            "required_analysis_skills": ["source_grounded_summary"],
            "pipeline": [
                {"step_id": "domain.route", "component": "DomainRouter"},
                {"step_id": "data_requirement.plan", "component": "DataRequirementPlanner"},
                {"step_id": "hybrid_retrieval.retrieve", "component": "RetrievalRouter"},
                {"step_id": "source_grounded_summary", "component": "OnlineSearchAnalysis"},
                {"step_id": "report.generate", "component": "ReportAgent"},
            ],
        },
        "selected_data_source": {
            "source_id": data.source_id,
            "connector_type": data.connector_type,
            "reason": "hybrid retrieval from external providers, RAG, and web search",
        },
        "data": {
            "source_id": data.source_id,
            "connector_type": data.connector_type,
            "query": data.query,
            "row_count": data.row_count,
        },
        "analysis_results": [_to_plain(analysis_result)],
        "chart": _to_plain(chart),
        "report": _to_plain(report),
        "trace": {
            "workflow_name": "online_search_analysis",
            "steps": [
                {"name": "domain.route", "status": "success", "metadata": {"domain": domain_intent.domain, "intent": domain_intent.intent}},
                {"name": "data_requirement.plan", "status": "success", "metadata": {"requires_citations": True}},
                *[
                    {
                        "name": f"{dataset.level.value}.retrieve" if dataset.level.value != "rag" else "rag.retrieve",
                        "status": "success",
                        "metadata": {"row_count": dataset.row_count, "provider": dataset.provider},
                    }
                    for dataset in intelligence.retrieval.datasets
                ],
                {"name": "source_grounded_summary", "status": "success", "metadata": {"source_count": len(citations)}},
                {"name": "report.generate", "status": "success", "metadata": {"title": report.title}},
            ],
        },
        "citations": citations,
        "retrieval_summary": {
            "status": intelligence.retrieval.status,
            "confidence": intelligence.fused_data.confidence,
            "sources": {
                source["source_id"]: source for source in intelligence.fused_data.sources
            },
            "failures": [_to_plain(failure) for failure in intelligence.retrieval.failures],
        },
    }


def _online_search_config(settings: Settings, request_config: dict[str, Any]) -> dict[str, Any]:
    config = {
        "provider": settings.online_search_provider,
        "tavily_api_key": settings.tavily_api_key,
        "brave_api_key": settings.brave_search_api_key,
        "baidu_qianfan_api_key": settings.baidu_qianfan_search_api_key,
        "tianapi_hot_rank_api_key": settings.tianapi_hot_rank_api_key,
        "alapi_hot_rank_api_key": settings.alapi_hot_rank_api_key,
        "timeout_seconds": settings.online_search_timeout_seconds,
    }
    config.update(request_config)
    return config


def _has_online_search_provider(config: dict[str, Any]) -> bool:
    return bool(
        config.get("_http_transport")
        or config.get("tavily_api_key")
        or config.get("brave_api_key")
        or config.get("baidu_qianfan_api_key")
        or config.get("tianapi_hot_rank_api_key")
        or config.get("alapi_hot_rank_api_key")
    )


def _rag_collection_name(settings: Settings) -> str:
    return next(
        spec.name
        for spec in build_default_collection_specs(
            vector_dim=settings.embedding_dimension,
            prefix=settings.milvus_collection_prefix,
        )
        if spec.logical_name == CollectionName.RAG_KNOWLEDGE_CHUNKS
    )


def _dedupe_citations(citations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for citation in citations:
        url = str(citation.get("url") or "")
        if not url or url in seen:
            continue
        seen.add(url)
        result.append(citation)
    return result


def _to_plain(value: Any) -> Any:
    if is_dataclass(value):
        return _to_plain(asdict(value))
    if isinstance(value, dict):
        return {key: _to_plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_plain(item) for item in value]
    if hasattr(value, "value"):
        return value.value
    return value

