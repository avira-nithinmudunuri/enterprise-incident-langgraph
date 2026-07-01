import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

load_dotenv()

# LangChain's Google client looks for GOOGLE_API_KEY; fall back to GEMINI_API_KEY.
if not os.getenv("GOOGLE_API_KEY") and os.getenv("GEMINI_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]

CHAT_MODEL = os.getenv("CHAT_MODEL", "gemini-2.5-flash")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/gemini-embedding-001")

# LangSmith reads these env vars automatically; only trace when explicitly
# enabled AND a key is present, so missing config never breaks a run.
LANGSMITH_ENABLED = (
    os.getenv("LANGSMITH_TRACING", "false").lower() == "true"
    and bool(os.getenv("LANGSMITH_API_KEY"))
)
if not LANGSMITH_ENABLED:
    os.environ["LANGSMITH_TRACING"] = "false"


def get_llm(temperature: float = 0.0) -> ChatGoogleGenerativeAI:
    """Return the shared Gemini chat model."""
    return ChatGoogleGenerativeAI(model=CHAT_MODEL, temperature=temperature)


def get_embeddings() -> GoogleGenerativeAIEmbeddings:
    """Return the shared Gemini embeddings model (for RAG vector stores)."""
    return GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)


if __name__ == "__main__":
    print(f"Chat model:      {CHAT_MODEL}")
    print(f"Embedding model: {EMBEDDING_MODEL}")
    if LANGSMITH_ENABLED:
        print(f"LangSmith:       ON (project={os.getenv('LANGSMITH_PROJECT')})")
    else:
        print("LangSmith:       off")

    llm = get_llm()
    reply = llm.invoke("Reply with exactly: LLM OK")
    print(f"LLM response:    {reply.content!r}")

    emb = get_embeddings()
    vector = emb.embed_query("connection pool exhausted")
    print(f"Embedding dims:  {len(vector)}")
    print("config.py self-test passed.")
