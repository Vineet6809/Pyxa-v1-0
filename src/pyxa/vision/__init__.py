"""
PyXA Vision Module - Screen Perception Layer

This module provides the "Two-Eyed" vision system:

1. REFLEX VISION (Fast Loop, <200ms):
   - Uses Windows.Media.Ocr via winsdk
   - Zero RAM overhead (OS shared library)
   - For: Click verification, menu reading, window titles

2. ANALYTICAL VISION (Slow Loop, 2-5s):
   - Uses DeepSeek-OCR2 (loaded on demand)
   - ~2.5GB RAM when active
   - For: Document parsing, complex UI analysis

⚠️ REQUIRES ARCHITECT ROLE:
   The WinRT bridge implementation (winsdk interop) requires
   the ARCHITECT to implement ctypes/WinRT structures correctly.
   This is a placeholder module.
"""

from typing import Optional, List, Tuple
from dataclasses import dataclass


@dataclass
class OCRResult:
    """Represents a text element found on screen."""
    text: str
    bbox: Tuple[int, int, int, int]  # (x1, y1, x2, y2)
    confidence: float


class ReflexVision:
    """
    Fast OCR using Windows.Media.Ocr
    
    Placeholder - Requires ARCHITECT implementation of winsdk bridge.
    
    Target API:
        from winrt.windows.media.ocr import OcrEngine
        from winrt.windows.graphics.imaging import SoftwareBitmap
    """
    
    def __init__(self):
        self._engine = None  # OcrEngine will be initialized by ARCHITECT
        self._is_available = False
    
    async def recognize(self, screenshot_buffer: bytes) -> List[OCRResult]:
        """
        Perform fast OCR on a screenshot buffer.
        
        Args:
            screenshot_buffer: Raw image bytes from mss capture
            
        Returns:
            List of OCRResult with text and bounding boxes
            
        ⚠️ PLACEHOLDER: Returns empty list until ARCHITECT implements.
        """
        # TODO: ARCHITECT - Implement Windows.Media.Ocr bridge
        # Key steps:
        # 1. Convert screenshot_buffer to SoftwareBitmap
        # 2. Call OcrEngine.recognize_async(bitmap)
        # 3. Parse OcrResult.Lines into our OCRResult format
        return []
    
    def is_available(self) -> bool:
        """Check if Windows OCR engine is available."""
        return self._is_available


class AnalyticalVision:
    """
    Deep document understanding using DeepSeek-OCR2
    
    Placeholder - Model is loaded on-demand to save RAM.
    
    ⚠️ WARNING: Loading this model consumes ~2.5GB RAM.
    Only load when explicitly needed for document analysis.
    """
    
    def __init__(self):
        self._model = None
        self._is_loaded = False
    
    def load_model(self) -> None:
        """
        Load DeepSeek-OCR2 model into memory.
        
        ⚠️ HEAVY: ~2.5GB RAM usage
        """
        # TODO: ARCHITECT - Implement model loading
        # Consider using llama-cpp-python GGUF for efficiency
        pass
    
    def unload_model(self) -> None:
        """Unload model to free RAM for other tasks."""
        self._model = None
        self._is_loaded = False
    
    async def analyze_document(self, image_path: str) -> str:
        """
        Perform deep analysis of a document/screenshot.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Markdown-formatted extraction of document content
        """
        # TODO: ARCHITECT - Implement DeepSeek-OCR2 inference
        return "⚠️ AnalyticalVision not yet implemented"


# Module-level singletons for easy access
reflex_vision = ReflexVision()
analytical_vision = AnalyticalVision()

__all__ = [
    "OCRResult",
    "ReflexVision", 
    "AnalyticalVision",
    "reflex_vision",
    "analytical_vision",
]
