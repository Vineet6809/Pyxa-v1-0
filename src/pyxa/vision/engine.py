"""
PyXA Vision Engine - Perception Orchestrator

The "Visual Cortex" of the agent.
Co-ordinates screen capture and OCR backends to produce a
unified VisionResult for the agent loop.

Modes:
- FAST (Default): WinRT OCR provided by PyWinRT (Reflex Vision)
- DEEP: DeepSeek-OCR2 provided by gradio_client (Analytical Vision)
"""

import time
import asyncio
from typing import Optional, List
from enum import Enum, auto

from pyxa.vision.types import VisionResult, OcrTextBlock
from pyxa.vision.capture import screen_capture
from pyxa.vision.backends.winrt_ocr import winrt_ocr_engine
from pyxa.vision.backends.deepseek import deepseek_engine


class VisionMode(Enum):
    FAST = auto()  # <200ms, raw text only
    DEEP = auto()  # ~2-5s, markdown, structure, logic


class VisionEngine:
    """
    Main entry point for PyXA perception.
    
    Usage:
        result = await vision_engine.capture_and_process(mode=VisionMode.FAST)
        print(f"I see: {result.ocr_text}")
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VisionEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        # Initialize backends if possible or lazy load
        # WinRT OCR needs async init, so we do it on first call or explicit init
        
    async def initialize(self):
        """Warm up the vision pipeline."""
        print("[VISION] Initializing engines...")
        await winrt_ocr_engine.initialize()
        
    async def capture_and_process(
        self, 
        mode: VisionMode = VisionMode.FAST
    ) -> VisionResult:
        """
        Capture screen and run OCR in one pass.
        
        Args:
            mode: FAST (WinRT) or DEEP (DeepSeek)
            
        Returns:
            VisionResult populated with image and text data.
        """
        # 1. Capture
        result = screen_capture.capture()
        
        # 2. Process based on mode
        if mode == VisionMode.FAST:
            await self._process_fast(result)
        elif mode == VisionMode.DEEP:
            await self._process_deep(result)
            
        return result
    
    async def _process_fast(self, result: VisionResult):
        """Run WinRT OCR."""
        # Ensure engine is ready
        if not winrt_ocr_engine._initialized:
            success = await winrt_ocr_engine.initialize()
            if not success:
                print("[VISION] ⚠️ OCR Engine initialization failed. Skipping recognition.")
                return
            
        ocr_blocks = await winrt_ocr_engine.recognize(result)
        
        # Store blocks in result.ui_elements or a dedicated field
        # For now, we flatten text for simpler LLM consumption
        full_text = " ".join([b.text for b in ocr_blocks])
        result.ocr_text = full_text
        
        # Store structured data (could extend VisionResult to hold blocks properly)
        result.ui_elements = [
            {
                "text": b.text,
                "bbox": b.bounding_box,
                "confidence": b.confidence
            }
            for b in ocr_blocks
        ]

    async def _process_deep(self, result: VisionResult):
        """Run DeepSeek analysis."""
        try:
            markdown = await deepseek_engine.analyze(result)
            result.ocr_text = markdown
            # DeepSeek doesn't return bounding boxes in this mode usually,
            # just structural text.
        except Exception as e:
            print(f"[VISION] Deep processing failed: {e}")
            result.ocr_text = "(Vision Error)"

# Singleton
vision_engine = VisionEngine()
