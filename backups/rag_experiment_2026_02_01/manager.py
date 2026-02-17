import copy

class ContextManager:
    """
    The Surgeon.
    Prevents 'Context Overflow' by removing useless data before sending to the Brain.
    """
    
    @staticmethod
    def prune(history: list, keep_last: int = 20) -> list:
        """
        Refines the history list.
        1. Dedupes sequential OCR logs (The biggest killer of context).
        2. Trims to a sliding window.
        """
        if not history:
            return []
            
        cleaned_history = []
        last_observation_hash = None
        
        # Pass 1: Deduplicate Observations
        for msg in history:
            if msg['role'] == 'user' and "[OCR]" in msg.get('content', ''):
                # Simple hash of the content to check for identical screens
                current_hash = hash(msg['content'])
                if current_hash == last_observation_hash:
                    # Screen hasn't changed. Skip this log.
                    continue 
                last_observation_hash = current_hash
            
            cleaned_history.append(msg)
            
        # Pass 2: Sliding Window
        # Always keep the first message (usually initial user intent if not system)
        # Keep the last 'keep_last' messages
        if len(cleaned_history) > keep_last:
            # If we have a massive history, slice it.
            # Assuming history[0] isn't system (system is passed separately usually)
            return cleaned_history[-keep_last:]
            
        return cleaned_history

    @staticmethod
    def estimate_tokens(text: str) -> int:
        # Crude estimation (4 chars ~= 1 token)
        return len(text) // 4

    @staticmethod
    def save_history(history: list, filepath: str = "brain_history.jsonl"):
        """
        Appends new messages to a persistent JSONL file.
        Used for long-term archival and future training.
        """
        import json
        import os
        
        try:
            with open(filepath, 'a', encoding='utf-8') as f:
                for msg in history:
                    # Only save if not already saved (simple check needed in real app, 
                    # but for now we assume this is called periodically with new items)
                    # Ideally, the agent loop calls this with *new* items only.
                    # For simplicity v1: We just append the current session dump on exit/crash?
                    # Better: The Agent Loop calls this every turn.
                    
                    json_line = json.dumps(msg, ensure_ascii=False)
                    f.write(json_line + "\n")
        except Exception as e:
            print(f"Failed to save history: {e}")

    @staticmethod
    def load_history(filepath: str = "brain_history.jsonl", last_n: int = 20) -> list:
        """
        Loads the last N conversation turns for a 'Warm Start'.
        """
        import json
        import os
        
        if not os.path.exists(filepath):
            return []
            
        lines = []
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                # Read all lines (inefficient for massive files, but fine for <100MB)
                # For massive files, use `deque(f, maxlen=N)`
                lines = f.readlines()
                
            # Parse only the last N lines
            raw_history = [json.loads(line) for line in lines[-last_n:]]
            return raw_history
        except Exception as e:
            print(f"Failed to load history: {e}")
            return []
