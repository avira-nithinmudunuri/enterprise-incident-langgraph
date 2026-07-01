from typing import Optional, TypedDict


class IncidentState(TypedDict):
    # --- Inputs (provided at kickoff, never mutated) ---
    incident_ticket: str
    affected_systems: str
    log_data: str
    business_context: str

    # --- Outputs (each key written by exactly one node) ---
    triage: Optional[dict]          # <- triage_node
    log_analysis: Optional[dict]    # <- log_node (parallel with triage)
    knowledge: Optional[dict]       # <- knowledge_node (needs triage)
    rca: Optional[dict]             # <- rca_node (fan-in: log + knowledge)
    remediation: Optional[dict]     # <- remediation_node (needs rca)
    final_report: Optional[str]     # <- report_node (needs everything)
