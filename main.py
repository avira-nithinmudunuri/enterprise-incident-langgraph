"""
Entry point — run the incident-intelligence graph on the demo scenario.
Usage (from the project folder, with the venv active):
python main.py
"""

from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

import config  # noqa: F401  (import loads .env via config.py)
from demo_inputs import DEMO_INPUTS
from graph import build_graph
from nodes import warm_retrievers

REPORT_PATH = Path("report.md")

# Durable checkpoint store. Unlike InMemorySaver, this file survives process
# exit, so a crashed run can resume from its last completed node.
CHECKPOINT_DB = "checkpoints.sqlite"

# One incident == one thread. Re-running with the same thread_id resumes that
# incident's saved state instead of starting a blank run.
THREAD_ID = "INC-2026-0847"


def main() -> None:
    # Build vector stores single-threaded before the parallel nodes run.
    print("Embedding data sources into vector stores...")
    warm_retrievers()

    print("Running incident intelligence pipeline (6 agents)...\n")
    with SqliteSaver.from_conn_string(CHECKPOINT_DB) as checkpointer:
        app = build_graph(checkpointer=checkpointer)
        run_config = {"configurable": {"thread_id": THREAD_ID}}
        final_state = app.invoke(DEMO_INPUTS, run_config)

    report = final_state.get("final_report", "")
    REPORT_PATH.write_text(report, encoding="utf-8")

    print("=" * 70)
    print(report)
    print("=" * 70)
    print(f"\nSaved report to {REPORT_PATH.resolve()}")
    print(f"Checkpoints persisted to {Path(CHECKPOINT_DB).resolve()} (thread: {THREAD_ID})")


if __name__ == "__main__":
    main()
