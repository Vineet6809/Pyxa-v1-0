
import time
import logging
from pathlib import Path
from typing import List, Set
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from pyxa.knowledge.ingest import FileIngester
from pyxa.memory.vector_store import knowledge_store

logger = logging.getLogger(__name__)

class KnowledgeEventHandler(FileSystemEventHandler):
    """Handles file system events for the Knowledge Watcher."""
    
    SUPPORTED_EXTENSIONS = {'.pdf', '.docx', '.doc', '.txt', '.md', '.py', '.json', '.yaml', '.yml', '.log'}
    
    def __init__(self):
        super().__init__()
        self._processing = False

    def _process_file(self, event_type: str, src_path: str):
        """Process a file: Parse -> Chunk -> Upsert."""
        path = Path(src_path)
        
        if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            return
            
        # Ignore temporary files
        if path.name.startswith(('~', '.')):
            return

        logger.info(f"[Watcher] File {event_type}: {path.name}")
        
        try:
            # 1. Ingest/Parse
            text = FileIngester.ingest_file(str(path))
            if not text:
                logger.warning(f"[Watcher] No text extracted from {path.name}")
                return
                
            # 2. Chunk
            chunks = FileIngester.chunk_text(text)
            
            # 3. Upsert to KnowledgeStore
            count = knowledge_store.upsert_document(str(path), chunks)
            logger.info(f"[Watcher] Upserted {count} chunks for {path.name}")
            
        except Exception as e:
            logger.error(f"[Watcher] Failed to process {path.name}: {e}")

    def on_created(self, event):
        if not event.is_directory:
            self._process_file("created", event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._process_file("modified", event.src_path)


class KnowledgeWatcher:
    """
    Manages filesystem observers for monitored folders.
    Singleton-style usage via the `librarian` instance.
    """
    
    def __init__(self):
        self.observer = Observer()
        self.handler = KnowledgeEventHandler()
        self.monitored_paths: Set[str] = set()
        self.running = False

    def start(self):
        """Start the watchdog observer."""
        if not self.running:
            self.observer.start()
            self.running = True
            logger.info("[Watcher] Knowledge Librarian started.")

    def stop(self):
        """Stop the watchdog observer."""
        if self.running:
            self.observer.stop()
            self.observer.join()
            self.running = False
            logger.info("[Watcher] Knowledge Librarian stopped.")

    def add_path(self, path: str):
        """Add a folder to monitor recursively."""
        p = Path(path).resolve()
        if not p.exists():
            logger.error(f"[Watcher] Path not found: {path}")
            return
            
        path_str = str(p)
        if path_str in self.monitored_paths:
            return

        logger.info(f"[Watcher] Monitoring: {path_str}")
        self.observer.schedule(self.handler, path_str, recursive=True)
        self.monitored_paths.add(path_str)
        
        # Initial scan of existing files
        self._scan_existing(p)

    def _scan_existing(self, path: Path):
        """Scan existing files in the folder on add."""
        logger.info(f"[Watcher] Scanning existing files in {path}...")
        for file_path in path.rglob("*"):
            if file_path.is_file():
                # Simulate a 'created' event for existing files
                self.handler._process_file("scanned", str(file_path))

# Global instance
librarian = KnowledgeWatcher()
