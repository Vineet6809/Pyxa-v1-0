import asyncio
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from pyxa.vision.backends.winrt_ocr import winrt_ocr_engine

async def main():
    print("Testing OCR Init...")
    success = await winrt_ocr_engine.initialize()
    print(f"Init result: {success}")

if __name__ == "__main__":
    asyncio.run(main())
