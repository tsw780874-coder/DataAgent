from dataclasses import dataclass

from app.data_analysis.nlu import QueryIntent
from app.data_analysis.schema import DataSourceSchema
from app.data_analysis.text_to_sql import SQLPlan, TextToSQLTranslator
from app.semantic.loader import SemanticLayer
from app.tools.sql_tool import SQLQueryResult, SQLTool


@dataclass(frozen=True)
class SQLAgentResult:
    plan: SQLPlan
    query_result: SQLQueryResult


class SQLAgent:
    def __init__(
        self,
        *,
        sql_tool: SQLTool,
        translator: TextToSQLTranslator | None = None,
        semantic_layer: SemanticLayer | None = None,
    ) -> None:
        self._sql_tool = sql_tool
        self._translator = translator or TextToSQLTranslator()
        self._semantic_layer = semantic_layer

    async def inspect_schema(self) -> DataSourceSchema:
        return await self._sql_tool.inspect_schema()

    def generate_sql(self, *, intent: QueryIntent, schema: DataSourceSchema) -> SQLPlan:
        if self._semantic_layer is None:
            raise RuntimeError("SemanticLayer is required before SQL generation")
        semantic_context = self._semantic_layer.context_for_domain(intent.domain.value)
        return self._translator.translate(intent, schema, semantic_context=semantic_context)

    async def execute(self, sql_plan: SQLPlan) -> SQLAgentResult:
        query_result = await self._sql_tool.query(sql_plan.sql)
        return SQLAgentResult(plan=sql_plan, query_result=query_result)
