"""Vector store abstraction for Model 5 (unstructured data).

This file attempts to use `chromadb` + `sentence-transformers` when available.
If those packages are not installed, it falls back to a simple text-similarity
search using TF-IDF as a safe lightweight alternative for MVP.
"""
from typing import List, Dict, Any
import os
import shutil
import subprocess
try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except Exception:
    CHROMADB_AVAILABLE = False

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import linear_kernel
    SKLEARN_AVAILABLE = True
except Exception:
    SKLEARN_AVAILABLE = False


class BaseVectorStore:
    def index_documents(self, docs: List[Dict[str, Any]]):
        raise NotImplementedError()

    def query(self, text: str, k: int = 5):
        raise NotImplementedError()


class ChromaVectorStore(BaseVectorStore):
    def __init__(self, collection_name: str = "unstructured", embedding_model_name: str = "all-MiniLM-L6-v2", persist_directory: str = None):
        import chromadb
        from chromadb.config import Settings
        from sentence_transformers import SentenceTransformer
        self.embedding_model = SentenceTransformer(embedding_model_name)
        # allow persisting to disk; default to data/chroma in repo
        if persist_directory is None:
            base = os.path.join(os.path.dirname(__file__), "data")
            os.makedirs(base, exist_ok=True)
            persist_directory = os.path.join(base, "chroma")
        # Try multiple Chroma client constructors to handle different versions/migrations.
        client = None
        tried_migration = False
        try:
            client = chromadb.Client(Settings(chroma_db_impl="duckdb+parquet", persist_directory=persist_directory))
        except Exception as e:
            # detect common deprecation/migration message and attempt to run chroma-migrate if available
            msg = str(e).lower()
            legacy_db = os.path.join(persist_directory or "", "chroma.sqlite3")
            migrator = shutil.which("chroma-migrate")
            if ("migrat" in msg or "deprecated" in msg or os.path.exists(legacy_db)) and migrator:
                try:
                    # best-effort: call chroma-migrate CLI pointing at the persistent folder
                    subprocess.run([migrator, persist_directory or "."], check=True, capture_output=True)
                    tried_migration = True
                    client = chromadb.Client(Settings(chroma_db_impl="duckdb+parquet", persist_directory=persist_directory))
                except Exception:
                    # swallow and continue to other constructors; we'll raise later if all fail
                    client = None
            if client is None:
                try:
                    # newer chroma versions may expose a PersistentClient
                    if hasattr(chromadb, "PersistentClient"):
                        client = chromadb.PersistentClient(path=persist_directory)
                    else:
                        client = chromadb.Client()
                except Exception:
                    # final fallback to simple client()
                    client = chromadb.Client()

        self.client = client
        try:
            self.collection = self.client.get_collection(collection_name)
        except Exception:
            self.collection = self.client.create_collection(collection_name)

    def index_documents(self, docs: List[Dict[str, Any]]):
        texts = [d.get("text", "") for d in docs]
        ids = [str(d.get("id", i)) for i, d in enumerate(docs)]
        metadatas = [{k: v for k, v in d.items() if k != "text"} for d in docs]
        embeddings = self.embedding_model.encode(texts, convert_to_numpy=True)
        self.collection.add(ids=ids, documents=texts, metadatas=metadatas, embeddings=embeddings)

    def query(self, text: str, k: int = 5):
        emb = self.embedding_model.encode([text], convert_to_numpy=True)
        res = self.collection.query(query_embeddings=emb, n_results=k, include=["documents", "metadatas", "distances"])
        return res


class TfidfVectorStore(BaseVectorStore):
    def __init__(self):
        self.texts = []
        self.metadatas = []
        self.vectorizer = TfidfVectorizer()
        self.matrix = None

    def index_documents(self, docs: List[Dict[str, Any]]):
        self.texts = [d.get("text", "") for d in docs]
        self.metadatas = [{k: v for k, v in d.items() if k != "text"} for d in docs]
        if len(self.texts) > 0:
            self.matrix = self.vectorizer.fit_transform(self.texts)

    def query(self, text: str, k: int = 5):
        if self.matrix is None:
            return {"documents": [], "metadatas": [], "distances": []}
        qv = self.vectorizer.transform([text])
        sims = linear_kernel(qv, self.matrix).flatten()
        idx = sims.argsort()[::-1][:k]
        return {
            "documents": [self.texts[i] for i in idx.tolist()],
            "metadatas": [self.metadatas[i] for i in idx.tolist()],
            "distances": sims[idx].tolist(),
        }


def create_default_store():
    # Prefer Chroma if available, but fall back to TF-IDF on any error.
    if CHROMADB_AVAILABLE:
        try:
            return ChromaVectorStore()
        except Exception:
            # fall back to TF-IDF if Chroma client fails to initialize
            pass
    if SKLEARN_AVAILABLE:
        return TfidfVectorStore()
    raise RuntimeError("No vector backend available. Install chromadb+sentence-transformers or scikit-learn.")
