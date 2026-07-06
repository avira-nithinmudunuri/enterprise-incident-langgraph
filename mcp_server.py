from functools import lru_cache
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from retrievers import (
    build_incident_retriever,
    build_log_retriever,
    build_metrics_retriever,
)

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"

mcp = FastMCP("enterprise-incident-intelligence")


@lru_cache(maxsize=1)
def _incident_retriever():
    return build_incident_retriever()


@lru_cache(maxsize=1)
def _log_retriever():
    return build_log_retriever()


@lru_cache(maxsize=1)
def _metrics_retriever():
    return build_metrics_retriever()


def _format_docs(docs) -> str:
    if not docs:
        return "No matching documents found."

    return "\n\n".join(
        f"Result {i}\nSource: {doc.metadata.get('source', 'unknown')}\n{doc.page_content}"
        for i, doc in enumerate(docs, start=1)
    )


@mcp.tool()
def search_incident_snapshot(query: str, k: int = 4) -> str:
    """Search the structured incident snapshot for severity, systems, symptoms, and KPIs."""
    docs = _incident_retriever().invoke(query)[:k]
    return _format_docs(docs)


@mcp.tool()
def search_application_logs(query: str, k: int = 4) -> str:
    """Search application logs for errors, anomalies, timestamps, and causal evidence."""
    docs = _log_retriever().invoke(query)[:k]
    return _format_docs(docs)


@mcp.tool()
def search_error_metrics(query: str, k: int = 4) -> str:
    """Search metric rows for threshold breaches, incident KPIs, and service-level signals."""
    docs = _metrics_retriever().invoke(query)[:k]
    return _format_docs(docs)


@mcp.tool()
def search_incident_evidence(query: str, k: int = 4) -> str:
    """Search incident snapshot, application logs, and metrics together for RCA evidence."""
    sections = [
        ("Incident Snapshot", _incident_retriever().invoke(query)[:k]),
        ("Application Logs", _log_retriever().invoke(query)[:k]),
        ("Error Metrics", _metrics_retriever().invoke(query)[:k]),
    ]
    return "\n\n".join(f"## {title}\n{_format_docs(docs)}" for title, docs in sections)


@mcp.resource("incident://snapshot")
def incident_snapshot() -> str:
    """Return the raw incident snapshot JSON."""
    return (DATA_DIR / "incident_snapshot.json").read_text(encoding="utf-8")


@mcp.resource("incident://logs")
def application_logs() -> str:
    """Return the raw application logs."""
    return (DATA_DIR / "application_logs.txt").read_text(encoding="utf-8")


@mcp.resource("incident://metrics")
def error_metrics() -> str:
    """Return the raw error metrics CSV."""
    return (DATA_DIR / "error_metrics.csv").read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run()
