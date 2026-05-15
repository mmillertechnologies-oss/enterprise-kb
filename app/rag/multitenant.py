"""
Multi-Tenant RAG Engine
Each team has completely isolated document collections
Team A cannot access Team B's documents — ever
"""

import os
import tempfile
import json
from datetime import datetime
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from dotenv import load_dotenv
import streamlit as st

load_dotenv()

VECTORSTORE_BASE = "./vectorstores"
METADATA_PATH = "./team_metadata.json"

# ── Anti-hallucination prompt ─────────────────────────────────────────────────
PROMPT = PromptTemplate(
    template="""You are a secure enterprise knowledge assistant.
Answer using ONLY the information in the context below.
If the answer is not found, say: "This information is not in the knowledge base."
Never make up information. Be professional and concise.

Context:
{context}

Question: {question}

Answer:""",
    input_variables=["context", "question"]
)


def _setup_openai():
    """Load OpenAI key from Streamlit secrets or env"""
    try:
        if hasattr(st, 'secrets') and "OPENAI_API_KEY" in st.secrets:
            os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
    except Exception:
        pass


def get_embeddings():
    _setup_openai()
    return OpenAIEmbeddings(
        model="text-embedding-3-small",
        openai_api_key=os.getenv("OPENAI_API_KEY")
    )


def get_llm():
    _setup_openai()
    return ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.1,
        openai_api_key=os.getenv("OPENAI_API_KEY")
    )


def get_team_store_path(team: str) -> str:
    """Each team gets their own isolated vector store directory"""
    path = os.path.join(VECTORSTORE_BASE, f"team_{team}")
    os.makedirs(path, exist_ok=True)
    return path


def load_metadata() -> dict:
    """Load team document metadata"""
    if os.path.exists(METADATA_PATH):
        with open(METADATA_PATH, "r") as f:
            return json.load(f)
    return {}


def save_metadata(meta: dict):
    with open(METADATA_PATH, "w") as f:
        json.dump(meta, f, indent=2)


def ingest_document(file_bytes: bytes, filename: str, team: str) -> dict:
    """
    Ingest a document into a team-isolated vector store.
    No other team can query this data.
    """
    suffix = "." + filename.split(".")[-1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        # Load document
        if suffix == ".pdf":
            loader = PyPDFLoader(tmp_path)
        else:
            loader = TextLoader(tmp_path, encoding="utf-8")

        documents = loader.load()
        for doc in documents:
            doc.metadata["source"] = filename
            doc.metadata["team"] = team
            doc.metadata["ingested_at"] = datetime.now().isoformat()

        # Chunk
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=512, chunk_overlap=64
        )
        chunks = splitter.split_documents(documents)

        # Store in team-isolated FAISS index
        embeddings = get_embeddings()
        store_path = get_team_store_path(team)
        index_path = os.path.join(store_path, "index")

        if os.path.exists(index_path):
            db = FAISS.load_local(index_path, embeddings, allow_dangerous_deserialization=True)
            db.add_documents(chunks)
        else:
            db = FAISS.from_documents(chunks, embeddings)
        db.save_local(index_path)

        # Update metadata
        meta = load_metadata()
        if team not in meta:
            meta[team] = {"documents": [], "total_chunks": 0, "total_queries": 0}

        meta[team]["documents"].append({
            "filename": filename,
            "pages": len(documents),
            "chunks": len(chunks),
            "ingested_at": datetime.now().isoformat(),
            "size_kb": round(len(file_bytes) / 1024, 1)
        })
        meta[team]["total_chunks"] = meta[team].get("total_chunks", 0) + len(chunks)
        save_metadata(meta)

        return {
            "filename": filename,
            "pages": len(documents),
            "chunks": len(chunks),
            "team": team
        }
    finally:
        os.unlink(tmp_path)


def query_team_kb(question: str, team: str) -> dict:
    """
    Query ONLY the specified team's knowledge base.
    Enforces complete data isolation between teams.
    """
    store_path = get_team_store_path(team)
    index_path = os.path.join(store_path, "index")

    if not os.path.exists(index_path):
        return {
            "answer": "No documents uploaded yet. Please upload documents to your knowledge base first.",
            "sources": [],
            "confidence": 0
        }

    embeddings = get_embeddings()
    db = FAISS.load_local(index_path, embeddings, allow_dangerous_deserialization=True)

    retriever = db.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 5}
    )

    llm = get_llm()
    chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=retriever,
        chain_type_kwargs={"prompt": PROMPT},
        return_source_documents=True
    )

    result = chain.invoke({"query": question})
    source_docs = result.get("source_documents", [])
    sources = list(set([d.metadata.get("source", "unknown") for d in source_docs]))

    # Update query count
    meta = load_metadata()
    if team in meta:
        meta[team]["total_queries"] = meta[team].get("total_queries", 0) + 1
        save_metadata(meta)

    return {
        "answer": result["result"],
        "sources": sources,
        "chunks_used": len(source_docs)
    }


def get_team_stats(team: str) -> dict:
    """Get document stats for a specific team"""
    meta = load_metadata()
    if team in meta:
        return meta[team]
    return {"documents": [], "total_chunks": 0, "total_queries": 0}


def get_all_team_stats() -> dict:
    """Admin only — get stats for all teams"""
    return load_metadata()


def delete_team_document(team: str, filename: str) -> bool:
    """Remove a document from team metadata (full reindex needed for vector removal)"""
    meta = load_metadata()
    if team in meta:
        meta[team]["documents"] = [
            d for d in meta[team]["documents"]
            if d["filename"] != filename
        ]
        save_metadata(meta)
        return True
    return False


def team_has_documents(team: str) -> bool:
    store_path = get_team_store_path(team)
    return os.path.exists(os.path.join(store_path, "index"))
