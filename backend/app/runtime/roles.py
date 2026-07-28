from abc import ABC

from app.runtime.nodes import AgentNode


class PlannerNode(AgentNode, ABC):
    """Planning node interface: turns user intent into an execution plan."""


class ExecutorNode(AgentNode, ABC):
    """Execution node interface: invokes tools and model calls according to plan state."""


class ReflectionNode(AgentNode, ABC):
    """Reflection node interface: critiques state and decides whether to finish or loop."""
