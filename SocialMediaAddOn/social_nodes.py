"""Agent nodes + functions for the social sentiment assistant.

- classify_node   : batch-classifies each post's sentiment (structured output)
- summarize_node  : computes the distribution and writes a qualitative rollup
- answer_question : grounded chatbot Q&A over the analyzed posts (retrieval)
"""

from config import get_llm
from social_ingest import batched, compute_distribution
from social_retrievers import build_social_retriever
from social_schemas import SentimentBatchOutput, SentimentSummary

CLASSIFY_SYS = (
    "You are a precise social-media sentiment analyst. For each post, assign a "
    "sentiment of positive, negative, neutral, or mixed, a 0-100 confidence, a "
    "short reason, and 1-3 concise theme tags. Account for sarcasm and context. "
    "Return one result per input post and copy each post_id exactly."
)

SUMMARY_SYS = (
    "You are a customer-insights analyst. Given classified social posts and their "
    "sentiment distribution, produce a concise, business-focused rollup: the top "
    "positive and negative themes, key complaints, key praise, recommended actions, "
    "and a one-paragraph overall summary. Base everything only on the provided posts."
)

QA_SYS = (
    "You are a social-media insights assistant. Answer the user's question using ONLY "
    "the analyzed posts provided as context. Cite specific post_ids as evidence. If "
    "the context does not support an answer, say so plainly instead of guessing."
)

BATCH_SIZE = 12


def classify_posts(posts: list[dict]) -> list[dict]:
    """Classify every post's sentiment, batching calls to the LLM."""
    llm = get_llm().with_structured_output(SentimentBatchOutput)
    results: list[dict] = []

    for batch in batched(posts, BATCH_SIZE):
        rendered = "\n".join(f"[{p['post_id']}] ({p['platform']}) {p['text']}" for p in batch)
        out = llm.invoke(
            [
                ("system", CLASSIFY_SYS),
                ("human", f"Classify these {len(batch)} posts:\n\n{rendered}"),
            ]
        )
        results.extend(r.model_dump() for r in out.results)

    return results


def classify_node(state: dict) -> dict:
    return {"sentiments": classify_posts(state["posts"])}


def summarize_node(state: dict) -> dict:
    posts_by_id = {p["post_id"]: p for p in state["posts"]}
    sentiments = state["sentiments"]
    distribution = compute_distribution(sentiments)

    rendered = "\n".join(
        f"[{s['sentiment']}] {posts_by_id.get(s['post_id'], {}).get('text', '')} "
        f"(themes: {', '.join(s.get('themes', []))})"
        for s in sentiments
    )

    llm = get_llm().with_structured_output(SentimentSummary)
    summary = llm.invoke(
        [
            ("system", SUMMARY_SYS),
            ("human", f"Distribution: {distribution}\n\nPosts:\n{rendered}\n\nWrite the summary."),
        ]
    )
    return {"distribution": distribution, "summary": summary.model_dump()}


def _content_to_text(content) -> str:
    """Normalize LLM message content (str or list of content blocks) to text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                parts.append(block.get("text", ""))
            else:
                parts.append(str(block))
        return "".join(parts).strip()
    return str(content)


def answer_question(question: str, results: list[dict]) -> str:
    """Grounded chatbot answer over the analyzed posts."""
    retriever = build_social_retriever(results)
    docs = retriever.invoke(question)
    context = "\n\n".join(d.page_content for d in docs)

    llm = get_llm()
    reply = llm.invoke(
        [
            ("system", QA_SYS),
            ("human", f"Question: {question}\n\nAnalyzed posts:\n{context}\n\nAnswer:"),
        ]
    )
    return _content_to_text(reply.content)
