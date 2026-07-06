from langchain_chroma import Chroma
from langchain_community.document_loaders import CSVLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pathlib import Path

from config import get_embeddings

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"


def _build_retriever(documents, collection_name: str, k: int = 4):
    """Embed `documents` into Chroma and return a top-k retriever.

    This is the shared 'Store + Retrieve' half of the RAG pipeline.
    """
    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=get_embeddings(),
        collection_name=collection_name,
    )
    return vectorstore.as_retriever(search_kwargs={"k": k})


def build_incident_retriever(k: int = 4):
    """Index the incident snapshot JSON (read as raw text — JSONLoader needs
    `jq`, which does not install cleanly on Windows)."""
    docs = TextLoader(str(DATA_DIR / "incident_snapshot.json"), encoding="utf-8").load()
    # Tiny file -> no splitting needed.
    return _build_retriever(docs, collection_name="incident_snapshot", k=k)


def build_metrics_retriever(k: int = 4):
    """Index error_metrics.csv — CSVLoader yields one Document per row, so each
    metric event is already its own perfectly-sized chunk."""
    docs = CSVLoader(file_path=str(DATA_DIR / "error_metrics.csv")).load()
    return _build_retriever(docs, collection_name="error_metrics", k=k)


def build_log_retriever(k: int = 4):
    """Index application_logs.txt — split so individual log lines stay intact.

    Putting "\\n" first in the separator list makes the splitter prefer
    breaking on line boundaries, so a stack trace / timestamped line is not
    cut in half mid-token.
    """
    raw_docs = TextLoader(str(DATA_DIR / "application_logs.txt"), encoding="utf-8").load()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n", " ", ""],
    )
    docs = splitter.split_documents(raw_docs)
    return _build_retriever(docs, collection_name="application_logs", k=k)


if __name__ == "__main__":
    print("Building log retriever...")
    log_retriever = build_log_retriever()

    query = "database connection pool exhausted"
    print(f"Query: {query!r}\n")
    results = log_retriever.invoke(query)
    for i, doc in enumerate(results, 1):
        print(f"--- hit {i} ---\n{doc.page_content}\n")
