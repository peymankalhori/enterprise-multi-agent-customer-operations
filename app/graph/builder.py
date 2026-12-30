from langgraph.graph import END, START, StateGraph

from app.graph.approval import approval_gate
from app.graph.nodes import (
    investigation_agent,
    knowledge_agent,
    manager_plan,
    manager_review,
    manager_synthesize,
)
from app.graph.state import AgentState


def build_graph(checkpointer=None):
    builder = StateGraph(AgentState)

    builder.add_node("manager_plan", manager_plan)
    builder.add_node("investigation", investigation_agent)
    builder.add_node("knowledge", knowledge_agent)
    builder.add_node("manager_review", manager_review)
    builder.add_node("manager_synthesize", manager_synthesize)
    builder.add_node("approval_gate", approval_gate)

    builder.add_edge(START, "manager_plan")

    builder.add_edge("manager_plan", "investigation")
    builder.add_edge("manager_plan", "knowledge")

    builder.add_edge(
        ["investigation", "knowledge"],
        "manager_review",
    )

    builder.add_edge("manager_review", "manager_synthesize")
    builder.add_edge("manager_synthesize", "approval_gate")
    builder.add_edge("approval_gate", END)

    return builder.compile(checkpointer=checkpointer)