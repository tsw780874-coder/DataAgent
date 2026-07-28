from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True)
class ModelCallTrace:
    model: str
    parameters: dict[str, Any]
    result: dict[str, Any]
    token_usage: dict[str, int]
    latency_ms: int
    timestamp: str


@dataclass(frozen=True)
class ToolCallTrace:
    tool_name: str
    parameters: dict[str, Any]
    result: dict[str, Any]
    latency_ms: int
    timestamp: str


@dataclass(frozen=True)
class AgentTrace:
    task_id: str
    user_input: str
    plan: dict[str, Any] = field(default_factory=dict)
    model_calls: list[ModelCallTrace] = field(default_factory=list)
    tool_calls: list[ToolCallTrace] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: utc_now().isoformat())
    updated_at: str = field(default_factory=lambda: utc_now().isoformat())

    @property
    def duration_ms(self) -> int:
        start = datetime.fromisoformat(self.created_at)
        end = datetime.fromisoformat(self.updated_at)
        return max(0, int((end - start).total_seconds() * 1000))

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["duration_ms"] = self.duration_ms
        return payload


@dataclass(frozen=True)
class RetrievalTrace:
    task_id: str
    source_id: str
    level: str
    source_type: str
    status: str
    row_count: int = 0
    error: str = ""
    latency_ms: int = 0
    timestamp: str = field(default_factory=lambda: utc_now().isoformat())


@dataclass(frozen=True)
class FusionTrace:
    task_id: str
    input_sources: int
    output_rows: int
    confidence: float
    conflicts: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: utc_now().isoformat())


@dataclass(frozen=True)
class RagTrace:
    task_id: str
    query: str
    top_k: int
    chunks_found: int
    max_score: float = 0.0
    latency_ms: int = 0
    timestamp: str = field(default_factory=lambda: utc_now().isoformat())


class InMemoryTraceStore:
    def __init__(self) -> None:
        self._traces: dict[str, AgentTrace] = {}

    def save(self, trace: AgentTrace) -> None:
        self._traces[trace.task_id] = trace

    def get(self, task_id: str) -> AgentTrace:
        try:
            return self._traces[task_id]
        except KeyError as exc:
            raise KeyError(f"Trace not found for task_id: {task_id}") from exc


class AgentTraceRecorder:
    def __init__(self, *, store: InMemoryTraceStore) -> None:
        self._store = store

    def start_task(self, *, task_id: str, user_input: str) -> AgentTrace:
        trace = AgentTrace(task_id=task_id, user_input=user_input)
        self._store.save(trace)
        return trace

    def record_plan(self, *, task_id: str, plan: dict[str, Any]) -> AgentTrace:
        trace = self._store.get(task_id)
        updated = AgentTrace(
            task_id=trace.task_id,
            user_input=trace.user_input,
            plan=plan,
            model_calls=trace.model_calls,
            tool_calls=trace.tool_calls,
            created_at=trace.created_at,
            updated_at=utc_now().isoformat(),
        )
        self._store.save(updated)
        return updated

    def record_model_call(
        self,
        *,
        task_id: str,
        model: str,
        parameters: dict[str, Any],
        result: dict[str, Any],
        input_tokens: int,
        output_tokens: int,
        latency_ms: int,
    ) -> AgentTrace:
        trace = self._store.get(task_id)
        call = ModelCallTrace(
            model=model,
            parameters=parameters,
            result=result,
            token_usage={
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
            },
            latency_ms=latency_ms,
            timestamp=utc_now().isoformat(),
        )
        updated = AgentTrace(
            task_id=trace.task_id,
            user_input=trace.user_input,
            plan=trace.plan,
            model_calls=[*trace.model_calls, call],
            tool_calls=trace.tool_calls,
            created_at=trace.created_at,
            updated_at=utc_now().isoformat(),
        )
        self._store.save(updated)
        return updated

    def record_tool_call(
        self,
        *,
        task_id: str,
        tool_name: str,
        parameters: dict[str, Any],
        result: dict[str, Any],
        latency_ms: int,
    ) -> AgentTrace:
        trace = self._store.get(task_id)
        call = ToolCallTrace(
            tool_name=tool_name,
            parameters=parameters,
            result=result,
            latency_ms=latency_ms,
            timestamp=utc_now().isoformat(),
        )
        updated = AgentTrace(
            task_id=trace.task_id,
            user_input=trace.user_input,
            plan=trace.plan,
            model_calls=trace.model_calls,
            tool_calls=[*trace.tool_calls, call],
            created_at=trace.created_at,
            updated_at=utc_now().isoformat(),
        )
        self._store.save(updated)
        return updated
