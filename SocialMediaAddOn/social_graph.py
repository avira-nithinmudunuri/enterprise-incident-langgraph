"""LangGraph pipeline for social sentiment analysis.

    START --> classify --> summarize --> END

Mirrors the incident graph's structure but for the social data domain.
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from social_nodes import classify_node, summarize_node


class SocialState(TypedDict):
    posts: list          # input: cleaned social posts
    sentiments: list     # <- classify_node
    distribution: dict   # <- summarize_node
    summary: dict        # <- summarize_node


def build_social_graph():
    g = StateGraph(SocialState)
    g.add_node("classify", classify_node)
    g.add_node("summarize", summarize_node)
    g.add_edge(START, "classify")
    g.add_edge("classify", "summarize")
    g.add_edge("summarize", END)
    return g.compile()
