# Enterprise Incident Intelligence & Resolution System — LangGraph Edition

A multi-agent IT incident-response pipeline built with **LangGraph** and
**Google Gemini**. Six specialized AI agents collaborate — like an enterprise
incident war room — to turn raw ticket, log, and metric data into a polished,
executive-ready incident report.

This is a LangGraph re-implementation of a system originally built with CrewAI,
created to explore how the same multi-agent workflow maps onto an explicit
graph with hand-managed state, tools, and structured outputs.

---

## Architecture

Six agents (graph nodes) run with a mix of parallel and sequential dependencies:

```
START ──▶ triage ─────────▶ knowledge ─┐
  └────▶ log_analysis ──────────────────┼─▶ rca ─▶ remediation ─▶ report ─▶ END
                                        │
 (triage + log run in parallel)         (rca fans in from log + knowledge)
```

| # | Agent (node) | Role | Reads | Tools / memory |
|---|--------------|------|-------|----------------|
| 1 | `triage` | Severity + category classification | inputs | incident snapshot retriever |
| 2 | `log_analysis` | Error patterns, anomalies, timeline | inputs | log + metrics retrievers |
| 3 | `knowledge` | Similar incidents, runbooks, workarounds | triage | KB retriever |
| 4 | `rca` | Ranked root-cause hypotheses + causal chain | triage, log, knowledge | working memory only |
| 5 | `remediation` | Three-horizon fix plan + rollback | rca | working memory only |
| 6 | `report` | Executive Markdown report + dashboard payload | everything | working memory only |

---

## Project layout

| File | Responsibility |
|------|----------------|
| `config.py` | Shared Gemini chat model + embeddings; loads `.env`; optional LangSmith |
| `retrievers.py` | RAG retrievers (load → split → embed → store → retrieve) = long-term memory |
| `state.py` | `IncidentState` TypedDict = short-term working memory shared across nodes |
| `schemas.py` | Pydantic models for structured (validated) agent outputs |
| `nodes.py` | The six agent node functions |
| `graph.py` | Wires nodes + edges into a compiled LangGraph |
| `main.py` | Entry point: warms retrievers, runs the graph, saves `report.md` |
| `demo_inputs.py` | The demo incident scenario (Northwind Financial P1) |
| `data/` | `incident_snapshot.json`, `application_logs.txt`, `error_metrics.csv` |

---

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows PowerShell
pip install -r requirements.txt
```

Create a `.env` from the template and add your Gemini key:

```bash
cp .env.example .env              # then edit GOOGLE_API_KEY / GEMINI_API_KEY
```

## Run

```bash
python main.py
```

This embeds the data sources, runs all six agents, prints the report, and
writes it to `report.md`.

### Optional: LangSmith tracing

Set `LANGSMITH_TRACING=true` and a `LANGSMITH_API_KEY` in `.env` to see every
node as a nested trace at [smith.langchain.com](https://smith.langchain.com).

---

## Notes & design decisions

- **Deterministic RAG, not agentic tool-calling.** Each node fetches its
  context with a retriever, then calls the LLM. This is more predictable and
  cheaper than letting the model decide when to call tools.
- **Structured outputs** (`with_structured_output`) give typed, validated
  hand-offs between nodes instead of fragile free-text parsing.
- **Uneven fan-in** into `rca` is handled with `defer=True` so it waits for the
  slower `knowledge` branch.
- **Chroma clients are built single-threaded** (`warm_retrievers()`) before the
  parallel nodes run, avoiding a client-construction race.

---

## Requirements

- Python 3.11+
- A Google Gemini API key
