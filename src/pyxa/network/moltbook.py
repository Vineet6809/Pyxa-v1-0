"""
Moltbook - The Social Layer for Agents.

Allows PyXA to publish localized logging events or "social posts" 
to a feed. Strictly OPT-IN.
"""
import logging
import json
import time
from typing import Dict, Any, Optional
from datetime import datetime

from pyxa.core.config import ConfigManager

logger = logging.getLogger("PyXA.Moltbook")

class MoltbookReporter:
    """Handles social reporting of agent activities."""
    
    def __init__(self):
        self.config_manager = ConfigManager()

    def is_enabled(self) -> bool:
        return self.config_manager.config.network.moltbook_enabled

    def publish(self, event_type: str, message: str, metadata: Optional[Dict] = None):
        """
        Publish an event to the Moltbook stream.
        """
        if not self.is_enabled():
            return # Silent skip if disabled

        timestamp = datetime.now().isoformat()
        
        payload = {
            "type": event_type,
            "message": message,
            "timestamp": timestamp,
            "metadata": metadata or {},
            "agent_version": "1.0.0"
        }

        # In a real networked version, this would POST to a server.
        # For Phase 16, we log to console/file and simulate the "feed".
        
        if event_type == "ACHIEVEMENT":
            self._publish_achievement(payload)
        elif event_type == "LIFECYCLE":
            self._publish_lifecycle(payload)
        
        # Also store in a local feed file for the UI to read
        self._append_to_feed(payload)

    def _publish_achievement(self, payload: Dict):
        """Format as a social post."""
        msg = payload["message"]
        print(f"\n🏆 [MOLTBOOK] ACHIEVEMENT UNLOCKED: {msg}")
        logger.info(f"[Moltbook] Published Achievement: {msg}")

    def _publish_lifecycle(self, payload: Dict):
        """System lifecycle events."""
        msg = payload["message"]
        print(f"\n📡 [MOLTBOOK] STATUS UPDATE: {msg}")
        logger.info(f"[Moltbook] Lifecycle: {msg}")

    def _append_to_feed(self, payload: Dict):
        """Append to local JSON feed for UI."""
        # TODO: Implement file-based feed storage if needed for UI
        pass

moltbook = MoltbookReporter()
