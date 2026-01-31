import time
import lancedb
import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional

class MemoryManager:
    """
    Manages long-term memory interaction using LanceDB.
    
    Schema:
    - id: str (Unique ID)
    - timestamp: float
    - user_query: str
    - agent_action: str
    - vector: vector(384) [Mocked for now]
    """
    
    DB_PATH = "data/memory"
    TABLE_NAME = "interactions"
    VECTOR_DIM = 384  # Standard for small models like all-MiniLM-L6-v2
    
    def __init__(self):
        self.db = lancedb.connect(self.DB_PATH)
        self._ensure_table()
        
    def _ensure_table(self):
        """Create the table if it doesn't exist."""
        if self.TABLE_NAME not in self.db.table_names():
            # Initial dummy data to define schema
            schema_data = pd.DataFrame([{
                "id": "init",
                "timestamp": time.time(),
                "user_query": "init",
                "agent_action": "init",
                "vector": np.zeros(self.VECTOR_DIM, dtype=np.float32)
            }])
            self.db.create_table(self.TABLE_NAME, data=schema_data)
            print(f"[MEMORY] Created table: {self.TABLE_NAME}")
        else:
            print(f"[MEMORY] Loaded table: {self.TABLE_NAME}")
            
    def _get_embedding(self, text: str) -> np.ndarray:
        """
        Mock embedding function.
        TODO: Replace with sentence-transformers or local embedding API.
        """
        # Return random normalized vector for scaffolding
        vec = np.random.rand(self.VECTOR_DIM).astype(np.float32)
        return vec / np.linalg.norm(vec)

    def add_interaction(self, user_query: str, agent_action: str):
        """Log a user interaction."""
        table = self.db.open_table(self.TABLE_NAME)
        
        # Mock embedding of the query context
        vector = self._get_embedding(user_query)
        
        entry = [{
            "id": f"{int(time.time()*1000)}",
            "timestamp": time.time(),
            "user_query": user_query,
            "agent_action": agent_action,
            "vector": vector
        }]
        
        table.add(entry)
        print(f"[MEMORY] Added interaction: {user_query[:30]}...")

    def search_similar(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Search for similar past interactions."""
        table = self.db.open_table(self.TABLE_NAME)
        vector = self._get_embedding(query)
        
        results = table.search(vector).limit(limit).to_pandas()
        
        # Convert to list of dicts
        return results.to_dict(orient="records")

# Singleton instance
memory_manager = MemoryManager()


# =============================================================================
# Phase 15: KnowledgeStore (The Librarian - RAG Backend)
# =============================================================================

import hashlib
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Lazy-load fastembed to avoid startup overhead
_embedding_model = None

# Custom cache directory to avoid Windows symlink issues (WinError 1314)
FASTEMBED_CACHE_DIR = Path(__file__).parent.parent.parent.parent / "data" / "models"

def _get_embedding_model():
    """Lazy initialization of fastembed model with Windows-compatible caching."""
    global _embedding_model
    if _embedding_model is None:
        import os
        
        # Set environment variable BEFORE importing TextEmbedding
        # This tells HuggingFace Hub to use a custom cache without symlinks
        cache_dir = str(FASTEMBED_CACHE_DIR.resolve())
        os.makedirs(cache_dir, exist_ok=True)
        os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
        os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"
        os.environ["FASTEMBED_CACHE_PATH"] = cache_dir
        
        try:
            from fastembed import TextEmbedding
            # Use a small, fast model optimized for CPU
            # cache_dir parameter ensures models are stored locally
            _embedding_model = TextEmbedding(
                model_name="BAAI/bge-small-en-v1.5",
                cache_dir=cache_dir
            )
            logger.info(f"[Knowledge] Loaded fastembed model: bge-small-en-v1.5 (cache: {cache_dir})")
        except ImportError:
            logger.error("[Knowledge] fastembed not installed!")
            raise
        except Exception as e:
            logger.error(f"[Knowledge] Failed to load embedding model: {e}")
            raise
    return _embedding_model


class KnowledgeStore:
    """
    RAG-enabled Knowledge Store using LanceDB and local fastembed embeddings.
    
    Schema:
    - id: str (hash of filepath + chunk index)
    - filename: str
    - filepath: str
    - chunk_text: str
    - vector: vector(384)
    - last_modified: float (timestamp)
    
    Privacy: All embeddings are generated locally. No cloud calls.
    """
    
    DB_PATH = "data/memory"
    TABLE_NAME = "knowledge"
    VECTOR_DIM = 384  # bge-small-en-v1.5 dimension
    
    _instance = None
    
    def __new__(cls):
        """Singleton pattern for centralized knowledge management."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self.db = lancedb.connect(self.DB_PATH)
        self._ensure_table()
        self._initialized = True
        
    def _ensure_table(self):
        """Create the knowledge table if it doesn't exist."""
        if self.TABLE_NAME not in self.db.table_names():
            # Schema definition via initial row
            schema_data = pd.DataFrame([{
                "id": "__schema__",
                "filename": "",
                "filepath": "",
                "chunk_text": "",
                "vector": np.zeros(self.VECTOR_DIM, dtype=np.float32),
                "last_modified": 0.0
            }])
            self.db.create_table(self.TABLE_NAME, data=schema_data)
            logger.info(f"[Knowledge] Created table: {self.TABLE_NAME}")
        else:
            logger.info(f"[Knowledge] Loaded table: {self.TABLE_NAME}")
    
    def _generate_chunk_id(self, filepath: str, chunk_index: int) -> str:
        """Generate deterministic ID for a chunk."""
        content = f"{filepath}::{chunk_index}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def _embed_texts(self, texts: List[str]) -> List[np.ndarray]:
        """Generate embeddings for a batch of texts locally."""
        model = _get_embedding_model()
        embeddings = list(model.embed(texts))
        return [np.array(e, dtype=np.float32) for e in embeddings]
    
    def upsert_document(self, filepath: str, text_chunks: List[str]) -> int:
        """
        Insert or update document chunks.
        
        1. Remove all existing chunks for this filepath.
        2. Embed new chunks locally.
        3. Add to LanceDB.
        
        Returns: Number of chunks added.
        """
        if not text_chunks:
            return 0
            
        table = self.db.open_table(self.TABLE_NAME)
        path = Path(filepath)
        filename = path.name
        
        # Step 1: Delete existing chunks for this file
        try:
            table.delete(f"filepath = '{filepath}'")
            logger.info(f"[Knowledge] Removed old chunks for: {filename}")
        except Exception as e:
            # May fail if no rows match, which is fine
            logger.debug(f"[Knowledge] Delete skipped: {e}")
        
        # Step 2: Generate embeddings (batch for efficiency)
        logger.info(f"[Knowledge] Embedding {len(text_chunks)} chunks for: {filename}")
        vectors = self._embed_texts(text_chunks)
        
        # Step 3: Prepare records
        last_modified = path.stat().st_mtime if path.exists() else time.time()
        records = []
        
        for i, (chunk, vec) in enumerate(zip(text_chunks, vectors)):
            records.append({
                "id": self._generate_chunk_id(filepath, i),
                "filename": filename,
                "filepath": str(filepath),
                "chunk_text": chunk,
                "vector": vec,
                "last_modified": last_modified
            })
        
        # Step 4: Add to table
        table.add(pd.DataFrame(records))
        logger.info(f"[Knowledge] Added {len(records)} chunks for: {filename}")
        
        return len(records)
    
    def query_knowledge(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """
        Semantic search over knowledge base.
        
        Args:
            query: Natural language query.
            k: Number of results to return.
            
        Returns:
            List of dicts with: filename, filepath, chunk_text, score
        """
        table = self.db.open_table(self.TABLE_NAME)
        
        # Embed query locally
        query_vec = self._embed_texts([query])[0]
        
        # LanceDB vector search
        results = (
            table
            .search(query_vec)
            .limit(k)
            .to_pandas()
        )
        
        # Filter out schema row
        results = results[results["id"] != "__schema__"]
        
        # Format output
        output = []
        for _, row in results.iterrows():
            output.append({
                "filename": row["filename"],
                "filepath": row["filepath"],
                "chunk_text": row["chunk_text"],
                "score": row.get("_distance", 0.0)  # LanceDB distance metric
            })
        
        return output
    
    def get_document_count(self) -> int:
        """Return unique document count in knowledge base."""
        table = self.db.open_table(self.TABLE_NAME)
        df = table.to_pandas()
        return df[df["id"] != "__schema__"]["filepath"].nunique()


# Singleton instance
knowledge_store = KnowledgeStore()
