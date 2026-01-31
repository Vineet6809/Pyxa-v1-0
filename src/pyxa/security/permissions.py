"""
Permission Manager for PyXA Security Layer.

Manages user approvals for community skills, persisting to JSON.
"""
import json
import threading
from pathlib import Path
from typing import Dict, Optional, Literal
from dataclasses import dataclass, asdict
from datetime import datetime
import logging

logger = logging.getLogger("PyXA.Permissions")

PermissionStatus = Literal["GRANTED", "DENIED", "PENDING"]

@dataclass
class PermissionRecord:
    skill_name: str
    status: PermissionStatus
    risk_level: str
    timestamp: str
    flags: list

class PermissionManager:
    """
    Manages skill execution permissions with JSON persistence.
    Thread-safe for concurrent access from AgentLoop and API.
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._permissions: Dict[str, PermissionRecord] = {}
        self._pending_approvals: Dict[str, threading.Event] = {}
        self._db_path = Path(__file__).parent.parent.parent.parent / "data" / "permissions.json"
        self._load()
        self._initialized = True
    
    def _load(self):
        """Load permissions from disk."""
        if self._db_path.exists():
            try:
                with open(self._db_path, "r") as f:
                    data = json.load(f)
                    for name, record in data.items():
                        self._permissions[name] = PermissionRecord(**record)
                logger.info(f"[Permissions] Loaded {len(self._permissions)} records")
            except Exception as e:
                logger.error(f"[Permissions] Failed to load: {e}")
    
    def _save(self):
        """Persist permissions to disk."""
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._db_path, "w") as f:
            data = {name: asdict(rec) for name, rec in self._permissions.items()}
            json.dump(data, f, indent=2)
    
    def check(self, skill_name: str) -> PermissionStatus:
        """
        Check if a skill is permitted to run.
        Returns GRANTED, DENIED, or PENDING.
        """
        record = self._permissions.get(skill_name)
        if record:
            return record.status
        return "PENDING"
    
    def is_granted(self, skill_name: str) -> bool:
        """Check if explicitly granted."""
        return self.check(skill_name) == "GRANTED"
    
    def request_approval(self, skill_name: str, risk_level: str, flags: list) -> threading.Event:
        """
        Create a pending approval request.
        Returns an Event that will be set when the user responds.
        """
        event = threading.Event()
        self._pending_approvals[skill_name] = event
        
        # Create pending record
        self._permissions[skill_name] = PermissionRecord(
            skill_name=skill_name,
            status="PENDING",
            risk_level=risk_level,
            timestamp=datetime.now().isoformat(),
            flags=flags
        )
        self._save()
        
        logger.info(f"[Permissions] Approval requested for '{skill_name}' (Risk: {risk_level})")
        return event
    
    def grant(self, skill_name: str) -> bool:
        """Grant permission for a skill."""
        if skill_name in self._permissions:
            self._permissions[skill_name].status = "GRANTED"
            self._permissions[skill_name].timestamp = datetime.now().isoformat()
        else:
            self._permissions[skill_name] = PermissionRecord(
                skill_name=skill_name,
                status="GRANTED",
                risk_level="UNKNOWN",
                timestamp=datetime.now().isoformat(),
                flags=[]
            )
        self._save()
        
        # Signal waiting threads
        if skill_name in self._pending_approvals:
            self._pending_approvals[skill_name].set()
            del self._pending_approvals[skill_name]
        
        logger.info(f"[Permissions] ✓ Granted: {skill_name}")
        return True
    
    def deny(self, skill_name: str) -> bool:
        """Deny permission for a skill."""
        if skill_name in self._permissions:
            self._permissions[skill_name].status = "DENIED"
            self._permissions[skill_name].timestamp = datetime.now().isoformat()
        else:
            self._permissions[skill_name] = PermissionRecord(
                skill_name=skill_name,
                status="DENIED",
                risk_level="UNKNOWN",
                timestamp=datetime.now().isoformat(),
                flags=[]
            )
        self._save()
        
        # Signal waiting threads
        if skill_name in self._pending_approvals:
            self._pending_approvals[skill_name].set()
            del self._pending_approvals[skill_name]
        
        logger.info(f"[Permissions] ✗ Denied: {skill_name}")
        return True
    
    def get_pending(self) -> list:
        """Get all pending approval requests."""
        return [
            asdict(rec) for rec in self._permissions.values()
            if rec.status == "PENDING"
        ]
    
    def get_all(self) -> Dict[str, dict]:
        """Get all permission records."""
        return {name: asdict(rec) for name, rec in self._permissions.items()}


# Singleton instance
permission_manager = PermissionManager()
