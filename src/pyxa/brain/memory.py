import os
import json
import logging
import math
import google.generativeai as genai
from pyxa.core.secrets import get_secret

logger = logging.getLogger("PyXA.Brain.Memory")

class MemoryBank:
    """
    Long-Term Semantic Memory (RAG).
    Uses Gemini Embeddings to store and retrieve relevant context.
    
    Structure:
    - memory.json: List of { "text": "...", "embedding": [0.1, -0.2...] }
    """
    def __init__(self, filepath="brain_memory.json"):
        self.filepath = filepath
        self.memories = [] # List of dicts
        self._load()
        
        # Configure Generic Embedding Model
        # We reuse the key logic from providers, but simplified here
        api_key = get_secret("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
        if api_key and "," in api_key:
            api_key = api_key.split(",")[0].strip()
            
        if api_key:
            genai.configure(api_key=api_key)
        else:
            logger.warning("No API Key for Memory Embedding")

    def _load(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, 'r', encoding='utf-8') as f:
                    self.memories = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load memory: {e}")
                
    def _save(self):
        try:
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump(self.memories, f)
        except Exception as e:
            logger.error(f"Failed to save memory: {e}")

    def add(self, text: str):
        """
        Embeds and stores text.
        """
        try:
            # Get Embedding (text-embedding-004 is current standard)
            result = genai.embed_content(
                model="models/text-embedding-004",
                content=text,
                task_type="retrieval_document"
            )
            embedding = result['embedding']
            
            self.memories.append({
                "text": text,
                "embedding": embedding
            })
            self._save()
            logger.info(f"🧠 Memory stored: '{text[:20]}...'")
        except Exception as e:
            logger.error(f"Memory Add Failed: {e}")

    def search(self, query: str, top_k: int = 3) -> list:
        """
        Finds relevant memories for the query.
        """
        if not self.memories:
            return []
            
        try:
            # Embed Query
            result = genai.embed_content(
                model="models/text-embedding-004",
                content=query,
                task_type="retrieval_query"
            )
            query_vec = result['embedding']
            
            # Calculate Cosine Similarity
            # (Dot product if normalized, but let's do manual cosine for safety)
            scores = []
            for mem in self.memories:
                vec = mem['embedding']
                dot_product = sum(a*b for a,b in zip(query_vec, vec))
                mag_q = math.sqrt(sum(a*a for a in query_vec))
                mag_v = math.sqrt(sum(b*b for b in vec))
                
                if mag_q * mag_v == 0:
                    similarity = 0
                else:
                    similarity = dot_product / (mag_q * mag_v)
                
                scores.append((similarity, mem['text']))
            
            # Sort Top K
            scores.sort(key=lambda x: x[0], reverse=True)
            return [text for score, text in scores[:top_k]]
            
        except Exception as e:
            logger.error(f"Memory Search Failed: {e}")
            return []
