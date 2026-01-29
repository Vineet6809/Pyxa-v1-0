"""
PyXA Screen Capture - High-Performance Desktop Vision

Implements the "Observe" phase's raw data acquisition.
Uses 'mss' for ultra-fast, cross-platform screen capture.
Enforces High-DPI awareness to ensure pixel-perfect coordinate mapping.

Architecture:
- Singleton 'ScreenCapture' instance
- Ctypes integration for Windows DPI awareness
- Returns convenient 'VisionResult' objects with numpy buffers
"""

import time
import ctypes
import platform
import numpy as np
import mss
from typing import Optional, Dict

from pyxa.vision.types import VisionResult


class ScreenCapture:
    """
    High-performance screen capture utility.
    
    Responsibilities:
    1. Configure OS-level High-DPI awareness
    2. Capture raw screen data via mss
    3. Convert to standardized numpy format (BGRA)
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ScreenCapture, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._sct = mss.mss()
        self._monitor_idx = 1  # Primary monitor
        self._set_dpi_awareness()
        self._initialized = True
        print("[VISION] ScreenCapture initialized (High-DPI Aware)")

    def _set_dpi_awareness(self) -> None:
        """
        Force the process to be Per-Monitor DPI Aware (V2).
        
        This prevents Windows from scaling the application, ensuring that
        coordinates returned by automation tools match the actual screen pixels.
        """
        if platform.system() != "Windows":
            return
            
        try:
            # PROCESS_PER_MONITOR_DPI_AWARE_V2 = 2
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
            print("[VISION] ✓ DPI Awareness set to Per-Monitor V2")
        except Exception as e:
            print(f"[VISION] ⚠️ Failed to set DPI awareness: {e}")
            # Fallback to older API
            try:
                ctypes.windll.user32.SetProcessDPIAware()
                print("[VISION] ✓ DPI Awareness set to System-DPI Aware (Fallback)")
            except Exception:
                pass

    def capture(self, monitor_idx: int = 1) -> VisionResult:
        """
        Capture the specified monitor state.
        
        Args:
            monitor_idx: 1-based index (1 is usually primary)
            
        Returns:
            VisionResult containing raw BGRA buffer and metadata
        """
        start_time = time.time()
        
        try:
            # 1. Capture via mss (returns raw bytes)
            # mss monitors dict: 1 is primary
            monitor = self._sct.monitors[monitor_idx]
            screenshot = self._sct.grab(monitor)
            
            # 2. Convert to efficient Numpy array
            # mss returns BGRA natively
            img_buffer = np.frombuffer(screenshot.raw, dtype=np.uint8)
            
            # Reshape: height, width, 4 channels (BGRA)
            width, height = screenshot.width, screenshot.height
            img_buffer = img_buffer.reshape((height, width, 4))
            
            # 3. Encapsulate in standard type
            result = VisionResult(
                timestamp=start_time,
                width=width,
                height=height,
                image_buffer=img_buffer,
                monitor_index=monitor_idx,
                dpi_scale=1.0  # Placeholder, would calculate real scale if needed
            )
            
            return result
            
        except Exception as e:
            print(f"[VISION] ❌ Capture failed: {e}")
            # return empty/black frame on failure to prevent crash
            empty = np.zeros((100, 100, 4), dtype=np.uint8)
            return VisionResult(time.time(), 100, 100, empty)
    
    def close(self):
        """Release resources."""
        self._sct.close()


# Module-level singleton
screen_capture = ScreenCapture()
