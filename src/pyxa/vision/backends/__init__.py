"""
PyXA Vision Backends - Package Initialization

This package contains OCR backend implementations.
Currently available:
- winrt_ocr: Native Windows.Media.Ocr via PyWinRT (recommended)
- paddle_ocr: PaddleOCR for cross-platform fallback (future)
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .winrt_ocr import WinRTOcrEngine

__all__ = [
    "WinRTOcrEngine",
]
