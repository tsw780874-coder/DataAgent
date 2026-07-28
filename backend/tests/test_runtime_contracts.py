import unittest

from app.runtime.agent_runtime import AgentRuntime
from app.models.gateway import ModelGateway
from app.workflows.engine import WorkflowEngine


class RuntimeContractTests(unittest.TestCase):
    def test_core_runtime_interfaces_are_abstract(self) -> None:
        with self.assertRaises(TypeError):
            AgentRuntime()

        with self.assertRaises(TypeError):
            ModelGateway()

        with self.assertRaises(TypeError):
            WorkflowEngine()


if __name__ == "__main__":
    unittest.main()
