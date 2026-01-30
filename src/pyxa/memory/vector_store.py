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
