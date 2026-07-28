from dataclasses import dataclass

from app.memory.store import MemoryStore
from app.runtime.agent_runtime import AgentInput, AgentResult, AgentRuntime
from app.runtime.checkpoint import CheckpointStore
from app.runtime.context import AgentRuntimeContext, ContextManager
from app.runtime.nodes import AgentNode, NodeResult
from app.runtime.state import AgentPhase, AgentState
from app.tools.registry import ToolRegistry


@dataclass(frozen=True)
class AgentGraph:
    planner: AgentNode
    executor: AgentNode
    reflection: AgentNode

    def node_for(self, phase: AgentPhase) -> AgentNode:
        if phase == AgentPhase.PLAN:
            return self.planner
        if phase == AgentPhase.EXECUTE:
            return self.executor
        if phase == AgentPhase.REFLECT:
            return self.reflection
        raise ValueError(f"No executable node for phase: {phase}")


class LangGraphAgentRuntime(AgentRuntime):
    def __init__(
        self,
        *,
        planner: AgentNode,
        executor: AgentNode,
        reflection: AgentNode,
        checkpoint_store: CheckpointStore,
        memory_store: MemoryStore,
        tool_registry: ToolRegistry,
        max_steps: int = 8,
        max_retries: int = 2,
    ) -> None:
        self._graph = AgentGraph(planner=planner, executor=executor, reflection=reflection)
        self._checkpoint_store = checkpoint_store
        self._context_manager = ContextManager(
            AgentRuntimeContext(memory_store=memory_store, tool_registry=tool_registry)
        )
        self._max_steps = max_steps
        self._max_retries = max(1, max_retries)

    async def run(self, agent_input: AgentInput) -> AgentResult:
        state = await self._context_manager.build_initial_state(agent_input)
        return await self._run_loop(state)

    async def resume(self, run_id: str) -> AgentResult:
        state = self._checkpoint_store.latest(run_id)
        if state is None:
            raise ValueError(f"No checkpoint found for run_id: {run_id}")
        return await self._run_loop(state)

    async def _run_loop(self, state: AgentState) -> AgentResult:
        self._checkpoint_store.save(state)

        while state.phase not in {AgentPhase.COMPLETED, AgentPhase.FAILED}:
            if state.step_count >= self._max_steps:
                state.phase = AgentPhase.FAILED
                state.errors.append("Maximum agent steps exceeded")
                self._checkpoint_store.save(state)
                break

            node = self._graph.node_for(state.phase)
            result = await self._run_node_with_retry(node, state)
            self._apply_result(state, result)
            state.step_count += 1
            self._checkpoint_store.save(state)

        return AgentResult(
            content="\n".join(state.messages),
            confidence=None if state.phase == AgentPhase.FAILED else 1.0,
            artifacts={
                **state.artifacts,
                "phase": state.phase.value,
                "errors": list(state.errors),
            },
        )

    async def _run_node_with_retry(self, node: AgentNode, state: AgentState) -> NodeResult:
        last_error: Exception | None = None
        for _attempt in range(1, self._max_retries + 1):
            try:
                return await node.run(state.copy())
            except Exception as exc:  # Framework catches node boundary failures for retry.
                last_error = exc
                state.errors.append(f"{node.name}: {exc}")
        state.phase = AgentPhase.FAILED
        raise RuntimeError(f"Node {node.name} failed after retries") from last_error

    def _apply_result(self, state: AgentState, result: NodeResult) -> None:
        updates = result.updates

        for message in updates.get("messages", []):
            state.messages.append(str(message))

        state.artifacts.update(updates.get("artifacts", {}))
        state.memory.update(updates.get("memory", {}))
        state.tool_results.update(updates.get("tool_results", {}))

        if result.next_phase is not None:
            state.phase = result.next_phase
