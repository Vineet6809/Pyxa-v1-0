"""
PyXA Vision Types - Standard Data Structures

Defines the core data structures for the perception layer.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple, Any
from enum import Enum
import numpy as np


class Orientation(Enum):
    """Screen orientation."""
    LANDSCAPE = "landscape"
    PORTRAIT = "portrait"


@dataclass
class BoundingBox:
    """
    Standard bounding box for UI elements.
    Coordinates are consistent with screen space.
    """
    left: int
    top: int
    width: int
    height: int
    
    @property
    def right(self) -> int:
        return self.left + self.width
    
    @property
    def bottom(self) -> int:
        return self.top + self.height
    
    @property
    def center(self) -> Tuple[int, int]:
        return (self.left + self.width // 2, self.top + self.height // 2)
    
    @property
    def area(self) -> int:
        return self.width * self.height


@dataclass
class VisionResult:
    """
    The standardized result of a perception cycle.
    
    Contains:
    - Raw image buffer (for verification/history)
    - Metadata (timestamp, resolution)
    - PII mask (regions to redact)
    - OCR textual data (if processed)
    """
    timestamp: float
    width: int
    height: int
    
    # Raw pixel data (BGRA uint8)
    image_buffer: np.ndarray
    
    # Screen metadata
    monitor_index: int = 0
    dpi_scale: float = 1.0
    
    # Processing results (optional, filled by downstream pipelines)
    ocr_text: Optional[str] = None
    ui_elements: List[Dict[str, Any]] = field(default_factory=list)
    pii_regions: List[BoundingBox] = field(default_factory=list)
    
    def __repr__(self) -> str:
        shape_str = f"{self.width}x{self.height}"
        return f"<VisionResult t={self.timestamp:.2f} res={shape_str} elements={len(self.ui_elements)}>"


@dataclass
class OcrTextBlock:
    """
    Represents a detected text block from OCR.
    """
    text: str
    confidence: float
    bounding_box: BoundingBox
    line_index: int = 0
    word_index: int = 0
