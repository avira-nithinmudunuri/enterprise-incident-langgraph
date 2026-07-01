from typing import List, Optional

from pydantic import BaseModel, Field


# --------------------------------------------------------------------------
# Triage
# --------------------------------------------------------------------------
class TriageOutput(BaseModel):
    incident_id: str
    severity: str = Field(description="One of P1, P2, P3, P4")
    category: str = Field(description="infra, app, security, network, or data")
    affected_systems: List[str]
    blast_radius: str
    initial_business_impact: str
    triage_confidence_score: int = Field(ge=0, le=100)
    recommended_response_team: List[str]
    escalation_required: bool
    reasoning_trace: str


# --------------------------------------------------------------------------
# Log analysis
# --------------------------------------------------------------------------
class ErrorPattern(BaseModel):
    pattern: str
    frequency: str
    severity: str


class Anomaly(BaseModel):
    type: str
    description: str
    affected_component: str


class LogAnalysisOutput(BaseModel):
    error_patterns: List[ErrorPattern]
    anomalies: List[Anomaly]
    event_timeline: List[str]
    impacted_components: List[str]
    suspected_failure_origin: str
    log_confidence_score: int = Field(ge=0, le=100)
    raw_evidence_snippets: List[str]


# --------------------------------------------------------------------------
# Knowledge retrieval
# --------------------------------------------------------------------------
class RetrievedIncident(BaseModel):
    incident_id: str
    similarity_score: int = Field(ge=0, le=100)
    resolution_summary: str


class Runbook(BaseModel):
    runbook_name: str
    applicability_score: int = Field(ge=0, le=100)
    key_steps: List[str]


class KnowledgeOutput(BaseModel):
    retrieved_incidents: List[RetrievedIncident]
    relevant_runbooks: List[Runbook]
    known_workarounds: List[str]
    knowledge_confidence_score: int = Field(ge=0, le=100)
    retrieval_reasoning_trace: str


# --------------------------------------------------------------------------
# Root cause analysis
# --------------------------------------------------------------------------
class RootCauseHypothesis(BaseModel):
    hypothesis: str
    probability_score: int = Field(ge=0, le=100)
    supporting_evidence: List[str]
    causal_chain: str


class BusinessImpact(BaseModel):
    revenue_impact: str
    sla_breach: bool
    sla_details: str
    customers_affected: str
    regulatory_risk: str


class RCAOutput(BaseModel):
    root_cause_hypotheses: List[RootCauseHypothesis]
    primary_root_cause: str
    contributing_factors: List[str]
    business_impact_assessment: BusinessImpact
    rca_confidence_score: int = Field(ge=0, le=100)
    reasoning_trace: str


# --------------------------------------------------------------------------
# Remediation
# --------------------------------------------------------------------------
class RemediationAction(BaseModel):
    action: str
    owner_role: str
    effort_estimate: str
    risk_level: str = Field(description="low, medium, or high")
    success_criteria: str


class RemediationOutput(BaseModel):
    immediate_actions: List[RemediationAction]
    short_term_fixes: List[RemediationAction]
    long_term_preventive_actions: List[RemediationAction]
    rollback_plan: str
    recommendation_confidence_score: int = Field(ge=0, le=100)
    next_steps: List[str]
    dashboard_summary: str = Field(
        description="Concise one-paragraph status summary for a BI/monitoring dashboard"
    )
