"""Contract tests for LangGraph-style state graph orchestration.

Tests verify:
1. SimpleStateGraph node execution and edge traversal
2. Conditional edge routing
3. Checkpoint persistence and resumption
4. Interrupt before/after for human-in-the-loop
5. Tool registry and invocation
6. Multi-step pipeline execution
"""

import unittest

from app.agents.graph import (
    END,
    Checkpoint,
    GraphState,
    InMemoryCheckpointer,
    SimpleStateGraph,
    ToolDefinition,
    ToolRegistry,
)


def greet_node(state: GraphState) -> GraphState:
    state.data["greeting"] = f"Hello, {state.data.get('name', 'World')}!"
    return state


def classify_node(state: GraphState) -> GraphState:
    question = state.data.get("question", "")
    if "code" in question.lower():
        state.data["category"] = "coding"
    elif "interview" in question.lower():
        state.data["category"] = "interview"
    else:
        state.data["category"] = "general"
    return state


def answer_node(state: GraphState) -> GraphState:
    state.data["answer"] = f"Answer for {state.data.get('category', 'unknown')} question."
    return state


def review_node(state: GraphState) -> GraphState:
    state.data["reviewed"] = True
    return state


class SimpleStateGraphContractTest(unittest.TestCase):
    def test_linear_graph(self) -> None:
        graph = SimpleStateGraph()
        graph.add_node("greet", greet_node)
        graph.set_entry_point("greet")
        graph.add_edge("greet", END)

        result = graph.invoke({"name": "EduAgent"})
        self.assertTrue(result.completed)
        self.assertEqual(result.data["greeting"], "Hello, EduAgent!")
        self.assertEqual(len(result.history), 1)

    def test_multi_step_graph(self) -> None:
        graph = SimpleStateGraph()
        graph.add_node("classify", classify_node)
        graph.add_node("answer", answer_node)
        graph.set_entry_point("classify")
        graph.add_edge("classify", "answer")
        graph.add_edge("answer", END)

        result = graph.invoke({"question": "How do I write code?"})
        self.assertTrue(result.completed)
        self.assertEqual(result.data["category"], "coding")
        self.assertIn("coding", result.data["answer"])

    def test_conditional_edges(self) -> None:
        def route(state: GraphState) -> str:
            category = state.data.get("category", "")
            if category == "coding":
                return "answer"
            return "review"

        graph = SimpleStateGraph()
        graph.add_node("classify", classify_node)
        graph.add_node("answer", answer_node)
        graph.add_node("review", review_node)
        graph.set_entry_point("classify")
        graph.add_conditional_edges("classify", route)
        graph.add_edge("answer", END)
        graph.add_edge("review", END)

        coding_result = graph.invoke({"question": "Write code for sorting"})
        self.assertEqual(coding_result.data["category"], "coding")
        self.assertIn("answer", coding_result.data)

        interview_result = graph.invoke({"question": "Prepare interview"})
        self.assertEqual(interview_result.data["category"], "interview")
        self.assertTrue(interview_result.data.get("reviewed"))


class CheckpointContractTest(unittest.TestCase):
    def test_checkpoint_save_and_load(self) -> None:
        checkpointer = InMemoryCheckpointer()
        cp = Checkpoint(thread_id="t1", step=2, node="answer", state_snapshot={"key": "value"})
        checkpointer.save(cp)

        loaded = checkpointer.load("t1")
        self.assertIsNotNone(loaded)
        assert loaded is not None
        self.assertEqual(loaded.thread_id, "t1")
        self.assertEqual(loaded.step, 2)
        self.assertEqual(loaded.state_snapshot["key"], "value")

    def test_list_checkpoints(self) -> None:
        checkpointer = InMemoryCheckpointer()
        checkpointer.save(Checkpoint("t1", 1, "a", {}))
        checkpointer.save(Checkpoint("t1", 2, "b", {}))
        self.assertEqual(len(checkpointer.list_checkpoints("t1")), 2)

    def test_load_nonexistent_returns_none(self) -> None:
        checkpointer = InMemoryCheckpointer()
        self.assertIsNone(checkpointer.load("nonexistent"))


class InterruptContractTest(unittest.TestCase):
    def test_interrupt_before(self) -> None:
        graph = SimpleStateGraph()
        graph.add_node("classify", classify_node)
        graph.add_node("review", review_node)
        graph.set_entry_point("classify")
        graph.add_edge("classify", "review")
        graph.add_edge("review", END)
        graph.set_interrupt_before("review")

        result = graph.invoke({"question": "General question"})
        self.assertTrue(result.interrupted)
        self.assertFalse(result.completed)
        self.assertNotIn("reviewed", result.data)

    def test_interrupt_after(self) -> None:
        graph = SimpleStateGraph()
        graph.add_node("classify", classify_node)
        graph.add_node("answer", answer_node)
        graph.set_entry_point("classify")
        graph.add_edge("classify", "answer")
        graph.add_edge("answer", END)
        graph.set_interrupt_after("classify")

        result = graph.invoke({"question": "Code question"})
        self.assertTrue(result.interrupted)
        self.assertEqual(result.data["category"], "coding")


class ToolRegistryContractTest(unittest.TestCase):
    def test_register_and_invoke(self) -> None:
        registry = ToolRegistry()
        registry.register(ToolDefinition(
            name="search_docs",
            description="Search knowledge documents",
            handler=lambda params: {"results": [f"doc about {params['query']}"]},
        ))

        self.assertIn("search_docs", registry.list_tools())
        result = registry.invoke("search_docs", {"query": "FastAPI"})
        self.assertIn("FastAPI", result["results"][0])

    def test_unknown_tool_raises(self) -> None:
        registry = ToolRegistry()
        with self.assertRaises(KeyError):
            registry.invoke("nonexistent", {})

    def test_graph_with_tools(self) -> None:
        graph = SimpleStateGraph()
        graph.register_tool(ToolDefinition(
            name="calculator",
            description="Simple math",
            handler=lambda p: {"result": p.get("a", 0) + p.get("b", 0)},
        ))
        self.assertIn("calculator", graph.tool_registry.list_tools())
        result = graph.tool_registry.invoke("calculator", {"a": 3, "b": 4})
        self.assertEqual(result["result"], 7)


if __name__ == "__main__":
    unittest.main()
