"""
Entry point — run the incident-intelligence graph on the demo scenario.
Usage (from the project folder, with the venv active):
python main.py
"""

import os
from pathlib import Path

import config
from demo_inputs import DEMO_INPUTS
from graph import build_graph
from nodes import warm_retrievers

REPORT_PATH = Path("report.md")


def main() -> None:
    app = build_graph()

    # Build vector stores single-threaded before the parallel nodes run.
    print("Embedding data sources into vector stores...")
    warm_retrievers()

    print("Running incident intelligence pipeline (6 agents)...\n")
    final_state = app.invoke(DEMO_INPUTS)

    report = final_state.get("final_report", "")
    REPORT_PATH.write_text(report, encoding="utf-8")

    print("=" * 70)
    print(report)
    print("=" * 70)
    print(f"\nSaved report to {REPORT_PATH.resolve()}")

    if config.LANGSMITH_ENABLED:
        print(f"LangSmith trace logged to project: {os.getenv('LANGSMITH_PROJECT')}")


if __name__ == "__main__":
    main()
