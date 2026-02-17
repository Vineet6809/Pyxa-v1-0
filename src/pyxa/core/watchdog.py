"""
PyXA Watchdog - Self-Healing System Monitor.

Features:
- Polls Backend API (http://localhost:8000/status) to ensure responsiveness.
- Monitors Godot Avatar Process via psutil.
- Automatically restarts components if they hang or crash.
"""

import time
import threading
import logging
import urllib.request
import psutil
from typing import Callable, Optional

logger = logging.getLogger("PyXA.Watchdog")

class SystemMonitor:
    """
    Background service that monitors system health and triggers healing.
    """
    
    def __init__(
        self, 
        restart_backend_callback: Callable[[], None],
        restart_godot_callback: Callable[[], None],
        godot_pid_provider: Callable[[], Optional[int]],
        interval: int = 5
    ):
        self._restart_backend = restart_backend_callback
        self._restart_godot = restart_godot_callback
        self._get_godot_pid = godot_pid_provider
        self._interval = interval
        self._running = False
        self._thread = None
        
        # State
        self.backend_failures = 0
        self.godot_failures = 0
        self.max_failures = 5 # Increased from 3 to prevent false positives

    def start(self):
        """Start the watchdog thread."""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True, name="WatchdogThread")
        self._thread.start()
        logger.info("[Watchdog] SystemMonitor started.")

    def stop(self):
        """Stop the monitoring thread."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
            
    def _monitor_loop(self):
        """Main monitoring loop."""
        # Startup grace period
        time.sleep(10) 
        
        while self._running:
            try:
                self.check_health()
            except Exception as e:
                logger.error(f"[Watchdog] Monitor error: {e}")
            
            time.sleep(self._interval)

    def check_health(self):
        """Verify status of all components."""
        # 1. Check Backend API
        if not self._check_api():
            self.backend_failures += 1
            logger.warning(f"[Watchdog] Backend unresponsive (Failures: {self.backend_failures}/{self.max_failures})")
            
            if self.backend_failures >= self.max_failures:
                logger.error("[Watchdog] Backend DEAD. Triggering HEAL...")
                self.heal_backend()
        else:
            if self.backend_failures > 0:
                logger.info("[Watchdog] Backend recovered.")
            self.backend_failures = 0

        # 2. Check Godot Process
        if not self._check_godot():
            self.godot_failures += 1
            # Usually Godot crashes immediately if it fails, so we might want instant restart
            # But let's stick to failure count to avoid rapid restart loops
            logger.warning(f"[Watchdog] Avatar process not found/zombie (Failures: {self.godot_failures})")
            
            if self.godot_failures >= 1: # Restart quicker for Godot
                logger.error("[Watchdog] Avatar DEAD. Triggering HEAL...")
                self.heal_godot()
        else:
            self.godot_failures = 0

    def _check_api(self) -> bool:
        """Ping the API status endpoint."""
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/status", timeout=4) as response:
                return response.status == 200
        except Exception:
            return False

    def _check_godot(self) -> bool:
        """Check if Godot process is running."""
        pid = self._get_godot_pid()
        if not pid:
            return False # PID not even known yet (or never started)
            
        if not psutil.pid_exists(pid):
            return False
            
        try:
            p = psutil.Process(pid)
            if p.status() == psutil.STATUS_ZOMBIE:
                return False
        except psutil.NoSuchProcess:
            return False
            
        return True

    def heal_backend(self):
        """Restart the backend service."""
        logger.info("[Watchdog] Healing Backend...")
        try:
            self._restart_backend()
            self.backend_failures = 0
            # Wait for startup
            time.sleep(5)
        except Exception as e:
            logger.error(f"[Watchdog] Failed to heal backend: {e}")

    def heal_godot(self):
        """Restart the Godot sidecar."""
        # logger.info("[Watchdog] Healing Avatar...")
        # DISABLED: User requested Avatar Off.
        logger.info("[Watchdog] Avatar is disabled. Skipping restart.")
        return 
        # try:
        #     self._restart_godot()
        #     self.godot_failures = 0
        #     time.sleep(5)
        # except Exception as e:
        #     logger.error(f"[Watchdog] Failed to heal avatar: {e}")
