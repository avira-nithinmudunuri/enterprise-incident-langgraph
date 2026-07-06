from langgraph.graph import END, START, StateGraph

from nodes import (
    knowledge_node,
    log_node,
    rca_node,
    remediation_node,
    report_node,
    triage_node,
)
from state import IncidentState


def build_graph(checkpointer=None):
    g = StateGraph(IncidentState)

    g.add_node("triage", triage_node)
    g.add_node("log_analysis", log_node)
    g.add_node("knowledge", knowledge_node)
    g.add_node("rca", rca_node, defer=True)
    g.add_node("remediation", remediation_node)
    g.add_node("report", report_node)

    # triage + log_analysis run in parallel from the start
    g.add_edge(START, "triage")
    g.add_edge(START, "log_analysis")

    # knowledge depends on triage only
    g.add_edge("triage", "knowledge")

    # rca fans in — waits for BOTH log_analysis and knowledge
    # (knowledge already implies triage completed)
    g.add_edge("log_analysis", "rca")
    g.add_edge("knowledge", "rca")

    # strictly sequential tail end
    g.add_edge("rca", "remediation")
    g.add_edge("remediation", "report")
    g.add_edge("report", END)

    return g.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    app = build_graph()
    # Print the graph as Mermaid (no extra deps) for a quick sanity check.
    print(app.get_graph().draw_mermaid())
