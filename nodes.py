from functools import lru_cache

from config import get_llm
from retrievers import (
    build_incident_retriever,
    build_log_retriever,
    build_metrics_retriever,
)
from schemas import (
    KnowledgeOutput,
    LogAnalysisOutput,
    RCAOutput,
    RemediationOutput,
    TriageOutput,
)


# --------------------------------------------------------------------------
# Retriever singletons (embed once, reuse)
# --------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _incident_retriever():
    return build_incident_retriever()


@lru_cache(maxsize=1)
def _log_retriever():
    return build_log_retriever()


@lru_cache(maxsize=1)
def _metrics_retriever():
    return build_metrics_retriever()


def warm_retrievers() -> None:
    _incident_retriever()
    _log_retriever()
    _metrics_retriever()


def _join(docs) -> str:
    """Flatten retrieved Documents into a single context string."""
    return "\n".join(d.page_content for d in docs)


# --------------------------------------------------------------------------
# Node 1 — Triage  (long-term memory: incident snapshot)
# --------------------------------------------------------------------------
TRIAGE_SYS = (
    "You are a Senior IT Incident Triage Specialist, ITIL-certified with 15+ years "
    "in enterprise NOC environments. You rapidly classify incident severity (P1-P4), "
    "categorize the issue (infra/app/security/network/data), identify blast radius, "
    "and assign calibrated confidence scores with a clear reasoning trace."
)


def triage_node(state: dict) -> dict:
    llm = get_llm().with_structured_output(TriageOutput)
    context = _join(_incident_retriever().invoke(state["incident_ticket"]))
    result = llm.invoke([
        ("system", TRIAGE_SYS),
        ("human",
         f"INCIDENT TICKET:\n{state['incident_ticket']}\n\n"
         f"AFFECTED SYSTEMS:\n{state['affected_systems']}\n\n"
         f"BUSINESS CONTEXT:\n{state['business_context']}\n\n"
         f"RETRIEVED INCIDENT SNAPSHOT:\n{context}\n\n"
         "Produce the structured triage report."),
    ])
    return {"triage": result.model_dump()}


# --------------------------------------------------------------------------
# Node 2 — Log analysis  (long-term memory: logs + metrics)
# --------------------------------------------------------------------------
LOG_SYS = (
    "You are an Enterprise Log Analysis and Anomaly Detection Engineer, a former "
    "hyperscaler SRE. You parse stack traces, reconstruct event timelines, detect "
    "cascading failures, and surface anomalies with timestamps and confidence scores."
)


def log_node(state: dict) -> dict:
    llm = get_llm().with_structured_output(LogAnalysisOutput)
    logs = _join(_log_retriever().invoke("errors anomalies failures timeline"))
    metrics = _join(_metrics_retriever().invoke("threshold breach spikes"))
    result = llm.invoke([
        ("system", LOG_SYS),
        ("human",
         f"RAW LOG DATA:\n{state['log_data']}\n\n"
         f"RETRIEVED LOG EVIDENCE:\n{logs}\n\n"
         f"RETRIEVED METRIC BREACHES:\n{metrics}\n\n"
         "Analyze the logs and produce the structured findings."),
    ])
    return {"log_analysis": result.model_dump()}


# --------------------------------------------------------------------------
# Node 3 — Knowledge retrieval  (needs triage; long-term memory: KB stand-in)
# --------------------------------------------------------------------------
KNOWLEDGE_SYS = (
    "You are an Enterprise Knowledge Base and Runbook Retrieval Specialist. Given a "
    "triage classification, you surface similar historical incidents, applicable "
    "runbooks, vendor advisories, and known workarounds as structured prior art. "
    "In a production system you would query internal wikis, CVE databases, and vendor "
    "docs; here, infer the most likely relevant prior art from the incident profile."
)


def knowledge_node(state: dict) -> dict:
    llm = get_llm().with_structured_output(KnowledgeOutput)
    triage = state["triage"]
    query = f"{triage['category']} {triage['severity']} {' '.join(triage['affected_systems'])}"
    context = _join(_incident_retriever().invoke(query))
    result = llm.invoke([
        ("system", KNOWLEDGE_SYS),
        ("human",
         f"TRIAGE CLASSIFICATION:\n{triage}\n\n"
         f"RETRIEVED INCIDENT CONTEXT:\n{context}\n\n"
         "Retrieve and structure the most relevant prior art."),
    ])
    return {"knowledge": result.model_dump()}


# --------------------------------------------------------------------------
# Node 4 — Root cause analysis  (fan-in: reasons over working memory only)
# --------------------------------------------------------------------------
RCA_SYS = (
    "You are a Principal Root Cause Analysis Engineer expert in fault-tree analysis "
    "and probabilistic RCA. You correlate triage, log, and knowledge findings into a "
    "ranked list of root-cause hypotheses with a causal chain, then assess full "
    "business impact against the provided business context."
)


def rca_node(state: dict) -> dict:
    llm = get_llm().with_structured_output(RCAOutput)
    result = llm.invoke([
        ("system", RCA_SYS),
        ("human",
         f"BUSINESS CONTEXT:\n{state['business_context']}\n\n"
         f"TRIAGE:\n{state['triage']}\n\n"
         f"LOG ANALYSIS:\n{state['log_analysis']}\n\n"
         f"KNOWLEDGE:\n{state['knowledge']}\n\n"
         "Determine the primary root cause with a probabilistic causal chain."),
    ])
    return {"rca": result.model_dump()}


# --------------------------------------------------------------------------
# Node 5 — Remediation  (needs rca; reasons over working memory)
# --------------------------------------------------------------------------
REMEDIATION_SYS = (
    "You are an Enterprise Remediation and Resilience Architect. From a confirmed root "
    "cause you produce a three-horizon plan — immediate mitigation, short-term fixes, "
    "and long-term preventive actions — each with owner role, effort, risk level, and "
    "success criteria, plus a rollback plan and dashboard-ready summary."
)


def remediation_node(state: dict) -> dict:
    llm = get_llm().with_structured_output(RemediationOutput)
    result = llm.invoke([
        ("system", REMEDIATION_SYS),
        ("human",
         f"ROOT CAUSE ANALYSIS:\n{state['rca']}\n\n"
         f"BUSINESS CONTEXT:\n{state['business_context']}\n\n"
         "Produce the three-horizon remediation plan."),
    ])
    return {"remediation": result.model_dump()}


# --------------------------------------------------------------------------
# Node 6 — Executive report  (needs everything; free-form Markdown output)
# --------------------------------------------------------------------------
REPORT_SYS = (
    "You are an Enterprise Incident Communications and Reporting Director. You "
    "synthesize all investigation outputs into a single polished Markdown document "
    "with three sections: (1) Technical Incident Report, (2) Executive Summary, and "
    "(3) Lessons Learned & Process Improvements. Write clearly for both engineers and "
    "executives. End with a fenced ```json dashboard_integration_payload``` block "
    "containing the structured triage, log, RCA, and remediation data."
)


def report_node(state: dict) -> dict:
    llm = get_llm()  # plain text/Markdown, no structured output
    reply = llm.invoke([
        ("system", REPORT_SYS),
        ("human",
         f"TRIAGE:\n{state['triage']}\n\n"
         f"LOG ANALYSIS:\n{state['log_analysis']}\n\n"
         f"KNOWLEDGE:\n{state['knowledge']}\n\n"
         f"ROOT CAUSE ANALYSIS:\n{state['rca']}\n\n"
         f"REMEDIATION:\n{state['remediation']}\n\n"
         "Write the final incident report now."),
    ])
    return {"final_report": reply.content}
