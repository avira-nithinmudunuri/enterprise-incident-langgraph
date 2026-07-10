"""Retriever over analyzed social posts = searchable memory for the chatbot.

Built in-memory from the merged analysis results so the `ask` command can
ground answers in the actual posts (text + sentiment + themes).
"""

from langchain_chroma import Chroma
from langchain_core.documents import Document

from config import get_embeddings


def _to_document(result: dict) -> Document:
    content = (
        f"post_id: {result['post_id']}\n"
        f"platform: {result.get('platform', 'unknown')}\n"
        f"sentiment: {result['sentiment']} (confidence {result.get('confidence', 0)})\n"
        f"themes: {', '.join(result.get('themes', []))}\n"
        f"text: {result['text']}"
    )
    return Document(page_content=content, metadata={"post_id": result["post_id"]})


def build_social_retriever(results: list[dict], k: int = 6):
    """Embed analyzed posts into Chroma and return a top-k retriever."""
    documents = [_to_document(r) for r in results]
    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=get_embeddings(),
        collection_name="social_posts",
    )
    return vectorstore.as_retriever(search_kwargs={"k": k})
