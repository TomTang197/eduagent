"""LangGraph-style state graph orchestration for agent pipelines.

Provides a protocol-based graph abstraction that mirrors LangGraph's
StateGraph API.  Supports:
- Node registration with handler functions
- Conditional edge routing
- Checkpoint persistence for human-in-the-loop
- InMemoryCheckpointer for contract testing

When langgraph is available, LangGraphAdapter wraps a real StateGraph.
Without it, SimpleStateGraph provides equivalent behavior in-process.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Protocol
from uuid import uuid4


# ── State & Checkpoint ──────────────────────────────────────────────────


@dataclass
class GraphState:
    thread_id: str
    step: int = 0
    current_node: str = "__start__"
    data: dict[str, Any] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)
    interrupted: bool = False
    completed: bool = False


@dataclass(frozen=True)
class Checkpoint:
    thread_id: str
    step: int
    node: str
    state_snapshot: dict[str, Any]


class Checkpointer(Protocol):
    def save(self, checkpoint: Checkpoint) -> None: ...
    def load(self, thread_id: str) -> Checkpoint | None: ...
    def list_checkpoints(self, thread_id: str) -> list[Checkpoint]: ...


class InMemoryCheckpointer:
    def __init__(self) -> None:
        self._store: dict[str, list[Checkpoint]] = {}

    def save(self, checkpoint: Checkpoint) -> None:
        self._store.setdefault(checkpoint.thread_id, []).append(checkpoint)

    def load(self, thread_id: str) -> Checkpoint | None:
        entries = self._store.get(thread_id, [])
        return entries[-1] if entries else None

    def list_checkpoints(self, thread_id: str) -> list[Checkpoint]:
        return list(self._store.get(thread_id, []))


# ── Tool definition ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    handler: Callable[[dict[str, Any]], Any]
    parameters: dict[str, str] = field(default_factory=dict)


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolDefinition | None:
        return self._tools.get(name)

    def list_tools(self) -> list[str]:
        return sorted(self._tools.keys())

    def invoke(self, name: str, params: dict[str, Any]) -> Any:
        tool = self._tools.get(name)
        if tool is None:
            raise KeyError(f"Unknown tool: {name}")
        return tool.handler(params)


# ── Node & Edge types ───────────────────────────────────────────────────

NodeHandler = Callable[[GraphState], GraphState]
EdgeRouter = Callable[[GraphState], str]

END = "__end__"
START = "__start__"


# ── SimpleStateGraph ────────────────────────────────────────────────────


class SimpleStateGraph:
    """In-process state graph that mirrors LangGraph's StateGraph API.

    Nodes are registered with add_node(), edges with add_edge() or
    add_conditional_edges().  invoke() runs the graph to completion
    or until an interrupt is set.
    """

    def __init__(self, checkpointer: Checkpointer | None = None) -> None:
        self._nodes: dict[str, NodeHandler] = {}
        self._edges: dict[str, str] = {}
        self._conditional_edges: dict[str, EdgeRouter] = {}
        self._entry_point: str = ""
        self._interrupt_before: set[str] = set()
        self._interrupt_after: set[str] = set()
        self._checkpointer = checkpointer or InMemoryCheckpointer()
        self._tools = ToolRegistry()

    def add_node(self, name: str, handler: NodeHandler) -> "SimpleStateGraph":
        self._nodes[name] = handler
        return self

    def add_edge(self, source: str, target: str) -> "SimpleStateGraph":
        self._edges[source] = target
        return self

    def add_conditional_edges(self, source: str, router: EdgeRouter) -> "SimpleStateGraph":
        self._conditional_edges[source] = router
        return self

    def set_entry_point(self, name: str) -> "SimpleStateGraph":
        self._entry_point = name
        return self

    def set_interrupt_before(self, *nodes: str) -> "SimpleStateGraph":
        self._interrupt_before.update(nodes)
        return self

    def set_interrupt_after(self, *nodes: str) -> "SimpleStateGraph":
        self._interrupt_after.update(nodes)
        return self

    def register_tool(self, tool: ToolDefinition) -> "SimpleStateGraph":
        self._tools.register(tool)
        return self

    @property
    def tool_registry(self) -> ToolRegistry:
        return self._tools

    def invoke(self, initial_data: dict[str, Any], thread_id: str | None = None) -> GraphState:
        tid = thread_id or f"thread-{uuid4().hex[:12]}"
        existing = self._checkpointer.load(tid)
        if existing and not initial_data.get("__resume__"):
            state = GraphState(thread_id=tid, step=existing.step,
                current_node=existing.node, data={**existing.state_snapshot, **initial_data})
        else:
            state = GraphState(thread_id=tid, data=initial_data, current_node=self._entry_point)

        max_steps = 50
        for _ in range(max_steps):
            node_name = state.current_node
            if node_name == END or state.completed:
                state.completed = True
                break
            handler = self._nodes.get(node_name)
            if handler is None:
                raise ValueError(f"Unknown node: {node_name}")

            if node_name in self._interrupt_before:
                state.interrupted = True
                self._checkpoint(state)
                break

            state = handler(state)
            state.step += 1
            state.history.append({"node": node_name, "step": state.step})

            if node_name in self._interrupt_after:
                state.interrupted = True
                self._checkpoint(state)
                break

            self._checkpoint(state)
            state.current_node = self._resolve_next(node_name, state)

        return state

    def _resolve_next(self, current: str, state: GraphState) -> str:
        if current in self._conditional_edges:
            return self._conditional_edges[current](state)
        return self._edges.get(current, END)

    def _checkpoint(self, state: GraphState) -> None:
        self._checkpointer.save(Checkpoint(
            thread_id=state.thread_id, step=state.step,
            node=state.current_node, state_snapshot=dict(state.data),
        ))
