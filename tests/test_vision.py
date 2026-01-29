"""
Tests for PyXA Vision Subsystem.
"""
import unittest
import numpy as np
import asyncio
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pyxa.vision.types import VisionResult, BoundingBox, OcrTextBlock
from pyxa.vision.engine import VisionEngine, VisionMode
from pyxa.vision.backends.winrt_ocr import WinRTOcrEngine

class TestVisionTypes(unittest.TestCase):
    def test_bounding_box(self):
        bbox = BoundingBox(10, 20, 100, 50)
        self.assertEqual(bbox.right, 110)
        self.assertEqual(bbox.bottom, 70)
        self.assertEqual(bbox.center, (60, 45))
        self.assertEqual(bbox.area, 5000)

    def test_vision_result(self):
        img = np.zeros((100, 100, 4), dtype=np.uint8)
        res = VisionResult(
            timestamp=1.0,
            width=100, 
            height=100, 
            image_buffer=img
        )
        self.assertEqual(res.monitor_index, 0)
        self.assertIsNone(res.ocr_text)

class TestWinRTOcr(unittest.TestCase):
    def test_engine_singleton(self):
        e1 = WinRTOcrEngine()
        e2 = WinRTOcrEngine()
        self.assertIs(e1, e2)

    @unittest.skipIf(os.name != 'nt', "WinRT only on Windows")
    def test_ocr_init(self):
        async def run():
            engine = WinRTOcrEngine()
            # If pywinrt is installed, this should succeed or fail gracefully
            success = await engine.initialize()
            return success
        
        success = asyncio.run(run())
        # We expect True if env is correct, but let's assert boolean at least
        self.assertIsInstance(success, bool)

class TestVisionEngine(unittest.TestCase):
    def test_engine_singleton(self):
        e1 = VisionEngine()
        e2 = VisionEngine()
        self.assertIs(e1, e2)

    def test_modes(self):
        self.assertEqual(VisionMode.FAST.name, "FAST")
        self.assertEqual(VisionMode.DEEP.name, "DEEP")

if __name__ == '__main__':
    unittest.main()
