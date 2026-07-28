import unittest

from app.memory.store import InMemoryMemoryStore
from app.runtime.agent_runtime import AgentContext, AgentInput
from app.runtime.nodes import AgentNode, NodeResult
from app.runtime.roles import ExecutorNode, PlannerNode, ReflectionNode
from app.runtime.state import AgentPhase, AgentState
from app.runtime.graph_runtime import LangGraphAgentRuntime
from app.runtime.checkpoint import InMemoryCheckpointStore
from app.tools.registry import ToolRegistry


class RecordingNode(AgentNode):
    def __init__(self, name: str, next_phase: AgentPhase, *, fail_once: bool = False) -> None:
        self.node_name = name
        self.next_phase = next_phase
        self.fail_once = fail_once
        self.calls = 0

    @property
    def name(self) -> str:
        return self.node_name

    async def run(self, state: AgentState) -> NodeResult:
        self.calls += 1
        if self.fail_once and self.calls == 1:
            raise RuntimeError(f"{self.name} temporary failure")
        return NodeResult(
            updates={
                "messages": [f"{self.name}:{self.calls}"],
                "artifacts": {self.name: self.calls},
            },
            next_phase=self.next_phase,
        )


class AgentRuntimeTests(unittest.IsolatedAsyncioTestCase):
    def test_runtime_role_interfaces_are_node_types(self) -> None:
        self.assertTrue(issubclass(PlannerNode, AgentNode))
        self.assertTrue(issubclass(ExecutorNode, AgentNode))
        self.assertTrue(issubclass(ReflectionNode, AgentNode))

    async def test_runs_planner_executor_reflection_loop_and_saves_checkpoints(self) -> None:
        checkpoints = InMemoryCheckpointStore()
        runtime = LangGraphAgentRuntime(
            planner=RecordingNode("planner", AgentPhase.EXECUTE),
            executor=RecordingNode("executor", AgentPhase.REFLECT),
            reflection=RecordingNode("reflection", AgentPhase.COMPLETED),
            checkpoint_store=checkpoints,
            memory_store=InMemoryMemoryStore(),
            tool_registry=ToolRegistry(),
        )

        result = await runtime.run(
            AgentInput(
                message="Analyze a generic dataset",
                context=AgentContext(tenant_id="tenant-1", user_id="user-1", trace_id="trace-1"),
            )
        )

        self.assertEqual(result.content, "planner:1\nexecutor:1\nreflection:1")
        saved = checkpoints.list("trace-1")
        self.assertEqual([checkpoint.phase for checkpoint in saved], [
            AgentPhase.PLAN,
            AgentPhase.EXECUTE,
            AgentPhase.REFLECT,
            AgentPhase.COMPLETED,
        ])

    async def test_retries_transient_node_failure(self) -> None:
        executor = RecordingNode("executor", AgentPhase.REFLECT, fail_once=True)
        runtime = LangGraphAgentRuntime(
            planner=RecordingNode("planner", AgentPhase.EXECUTE),
            executor=executor,
            reflection=RecordingNode("reflection", AgentPhase.COMPLETED),
            checkpoint_store=InMemoryCheckpointStore(),
            memory_store=InMemoryMemoryStore(),
            tool_registry=ToolRegistry(),
            max_retries=2,
        )

        result = await runtime.run(
            AgentInput(
                message="Retry me",
                context=AgentContext(tenant_id="tenant-1", user_id="user-1", trace_id="trace-retry"),
            )
        )

        self.assertIn("executor:2", result.content)
        self.assertEqual(executor.calls, 2)

    async def test_resumes_from_latest_checkpoint(self) -> None:
        checkpoints = InMemoryCheckpointStore()
        runtime = LangGraphAgentRuntime(
            planner=RecordingNode("planner", AgentPhase.EXECUTE),
            executor=RecordingNode("executor", AgentPhase.REFLECT),
            reflection=RecordingNode("reflection", AgentPhase.COMPLETED),
            checkpoint_store=checkpoints,
            memory_store=InMemoryMemoryStore(),
            tool_registry=ToolRegistry(),
        )
        checkpoints.save(
            AgentState(
                run_id="trace-resume",
                tenant_id="tenant-1",
                user_id="user-1",
                input_message="Resume me",
                phase=AgentPhase.EXECUTE,
                messages=["planner:previous"],
                artifacts={"planner": 1},
            )
        )

        result = await runtime.resume("trace-resume")

        self.assertEqual(result.content, "planner:previous\nexecutor:1\nreflection:1")


if __name__ == "__main__":
    unittest.main()
