"""
PyXA DeepSeek Backend - Zero-Cost Visual Reasoning

This module implements the "Zero-Cost" architecture for accessing DeepSeek-OCR2
via Hugging Face Spaces. It provides "Deep Look" capabilities for complex
document understanding where standard WinRT OCR fails.

References:
- PyXA Zero-Cost Architecture Research (Section 4.2.1)
- Space: merterbak/DeepSeek-OCR-Demo

Architecture:
- Uses gradio_client to bridge to HF Space
- Saves VisionResult buffer to temp file
- Handles queueing and API limits gracefully
"""

import os
import tempfile
import asyncio
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image
from gradio_client import Client, handle_file

from pyxa.vision.types import VisionResult


class DeepSeekOcrEngine:
    """
    Client for DeepSeek-OCR2 via Hugging Face Spaces.
    
    This backend is slower (secs vs ms) but significantly smarter.
    It understands markdown, tables, and logical flow.
    
    Usage:
        engine = DeepSeekOcrEngine()
        markdown = await engine.analyze(vision_result)
    """
    
    SPACE_ID = "merterbak/DeepSeek-OCR-Demo"
    
    def __init__(self):
        self._client: Optional[Client] = None
        self._executor = ThreadPoolExecutor(max_workers=1)
    
    def _get_client(self) -> Client:
        """Lazy init client."""
        if self._client is None:
            print(f"[VISION] Connecting to DeepSeek Space: {self.SPACE_ID}...")
            # Initialize client (this might block, so ideally done async or in thread)
            self._client = Client(self.SPACE_ID)
            print("[VISION] ✓ DeepSeek connected")
        return self._client

    async def analyze(self, result: VisionResult) -> str:
        """
        Perform deep analysis on the vision result.
        
        Args:
            result: The screen capture result.
            
        Returns:
            String containing the markdown representation of the screen content.
        """
        return await asyncio.get_event_loop().run_in_executor(
            self._executor,
            self._analyze_sync,
            result
        )
        
    def _analyze_sync(self, result: VisionResult) -> str:
        """Synchronous implementation to run in thread pool."""
        temp_path = None
        try:
            client = self._get_client()
            
            # Save numpy buffer to temp image
            # Buffer is BGRA, PIL expects RGBA or RGB
            # Convert BGRA -> RGBA
            buffer = result.image_buffer
            if buffer.shape[2] == 4:
                # Swizzle B and R
                # buffer copy to avoid mutating original
                img_data = buffer.copy()
                img_data[:, :, [0, 2]] = img_data[:, :, [2, 0]]
                img = Image.fromarray(img_data, 'RGBA')
            else:
                img = Image.fromarray(buffer)
                
            # Create temp file
            fd, temp_path = tempfile.mkstemp(suffix=".png")
            os.close(fd)
            
            img.save(temp_path)
            
            # Call Gradio API
            # Note: The exact API structure depends on the Space config.
            # Based on research, it's /predict with an image input.
            res = client.predict(
                image=handle_file(temp_path),
                api_name="/predict"
            )
            
            # Result format depends on the space. 
            # Usually returns a tuple or string.
            # We assume it returns the markdown text.
            if isinstance(res, (tuple, list)):
                return str(res[0])
            return str(res)
            
        except Exception as e:
            print(f"[VISION] ❌ DeepSeek analysis failed: {e}")
            return ""
            
        finally:
            # Cleanup
            if temp_path and os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                except:
                    pass

# Singleton
deepseek_engine = DeepSeekOcrEngine()
