from dataclasses import dataclass

from app.memory.store import MemoryStore
from app.runtime.agent_runtime import AgentInput
from app.runtime.state import AgentPhase, AgentState
from app.tools.registry import ToolRegistry


@dataclass(frozen=True)
class AgentRuntimeContext:
    memory_store: MemoryStore
    tool_registry: ToolRegistry


class ContextManager:
    def __init__(self, runtime_context: AgentRuntimeContext) -> None:
        self._runtime_context = runtime_context

    async def build_initial_state(self, agent_input: AgentInput) -> AgentState:
        memory = await self._runtime_context.memory_store.search(
            tenant_id=agent_input.context.tenant_id,
            user_id=agent_input.context.user_id,
            query=agent_input.message,
        )
        return AgentState(
            run_id=agent_input.context.trace_id,
            tenant_id=agent_input.context.tenant_id,
            user_id=agent_input.context.user_id,
            input_message=agent_input.message,
            phase=AgentPhase.PLAN,
            memory=memory,
        )
