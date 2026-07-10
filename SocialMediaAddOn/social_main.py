"""Social sentiment assistant — command-line entry point.

Two commands are available:
    - analyze: Classifies posts, summarizes sentiment, and writes to sentiment_results.json and sentiment_summary.md
    - ask: Loads the saved results and answers a grounded question about them.

Usage:
python social_main.py analyze social_post.xlsx --limit 100
python social_main.py ask "What are customers most upset about?"
"""

import argparse
import json
import sys
from pathlib import Path

ADDON_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = ADDON_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import config
from social_ingest import load_posts, merge_results
from social_nodes import answer_question

RESULTS_PATH = ADDON_DIR / "sentiment_results.json"
SUMMARY_PATH = ADDON_DIR / "sentiment_summary.md"


def _resolve_input_path(path: str) -> Path:
    p = Path(path)
    if p.exists():
        return p
    project_path = PROJECT_ROOT / p
    if project_path.exists():
        return project_path
    return p


def _build_summary_md(distribution: dict, summary: dict) -> str:
    counts = distribution["counts"]
    pct = distribution["percentages"]
    lines = [
        "# Social Media Sentiment Summary",
        "",
        f"**Total posts analyzed:** {distribution['total']}",
        "",
        "## Sentiment Distribution",
        "",
        "| Sentiment | Count | Percent |",
        "|-----------|-------|---------|",
        f"| Positive | {counts['positive']} | {pct['positive']}% |",
        f"| Negative | {counts['negative']} | {pct['negative']}% |",
        f"| Neutral | {counts['neutral']} | {pct['neutral']}% |",
        f"| Mixed | {counts['mixed']} | {pct['mixed']}% |",
        "",
        "## Overall Summary",
        "",
        summary.get("overall_summary", ""),
        "",
        "## Top Negative Themes",
        "",
        *[f"- {t}" for t in summary.get("top_negative_themes", [])],
        "",
        "## Top Positive Themes",
        "",
        *[f"- {t}" for t in summary.get("top_positive_themes", [])],
        "",
        "## Key Complaints",
        "",
        *[f"- {c}" for c in summary.get("key_complaints", [])],
        "",
        "## Key Praise",
        "",
        *[f"- {p}" for p in summary.get("key_praise", [])],
        "",
        "## Recommended Actions",
        "",
        *[f"- {a}" for a in summary.get("recommended_actions", [])],
        "",
    ]
    return "\n".join(lines)


def run_analyze(path: str, limit: int | None = None) -> None:
    from social_graph import build_social_graph

    try:
        posts = load_posts(_resolve_input_path(path))
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}")
        sys.exit(1)

    total_loaded = len(posts)
    if limit is not None:
        if limit <= 0:
            print("Error: --limit must be greater than 0.")
            sys.exit(1)
        posts = posts[:limit]
        print(f"Loaded {total_loaded} posts. Analyzing first {len(posts)} posts...")
    else:
        print(f"Loaded {len(posts)} posts. Analyzing sentiment...")

    app = build_social_graph()
    final_state = app.invoke({"posts": posts})

    sentiments = final_state["sentiments"]
    distribution = final_state["distribution"]
    summary = final_state["summary"]

    merged = merge_results(posts, sentiments)
    RESULTS_PATH.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    SUMMARY_PATH.write_text(_build_summary_md(distribution, summary), encoding="utf-8")

    counts = distribution["counts"]
    print("\nSentiment distribution:")
    for label in ("positive", "negative", "neutral", "mixed"):
        print(f"  {label:9} {counts[label]:3}  ({distribution['percentages'][label]}%)")
    print(f"\nSaved per-post results to {RESULTS_PATH.resolve()}")
    print(f"Saved summary to {SUMMARY_PATH.resolve()}")


def run_ask(question: str) -> None:
    if not RESULTS_PATH.exists():
        print("Error: no analysis found. Run 'analyze <csv>' first.")
        sys.exit(1)

    try:
        results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print(f"Error: {RESULTS_PATH} is corrupted. Re-run 'analyze <csv>'.")
        sys.exit(1)

    if not results:
        print("Error: analysis file has no posts. Re-run 'analyze <csv>'.")
        sys.exit(1)

    print(f"Q: {question}\n")
    print(answer_question(question, results))


def main() -> None:
    parser = argparse.ArgumentParser(description="Social media sentiment assistant")
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="Analyze a CSV of social posts")
    p_analyze.add_argument("path", help="Path to the social posts CSV")
    p_analyze.add_argument(
        "--limit",
        type=int,
        help="Analyze only the first N posts. Recommended for large exports.",
    )

    p_ask = sub.add_parser("ask", help="Ask a question about the analyzed posts")
    p_ask.add_argument("question", help="Your question (in quotes)")

    args = parser.parse_args()
    if args.command == "analyze":
        run_analyze(args.path, args.limit)
    elif args.command == "ask":
        run_ask(args.question)


if __name__ == "__main__":
    main()
