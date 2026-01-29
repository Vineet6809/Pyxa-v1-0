"""Test full bitmap pipeline in PyWinRT 3.x"""
import numpy as np

from winrt.windows.security.cryptography import CryptographicBuffer
from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode
from winrt.windows.storage.streams import IBuffer

# Create a small test buffer (10x10 BGRA)
width, height = 10, 10
test_data = np.zeros((height, width, 4), dtype=np.uint8)
raw_bytes = test_data.tobytes()

print(f"Test buffer: {width}x{height}, {len(raw_bytes)} bytes")

# Step 1: Create IBuffer
print("\n1. Creating IBuffer...")
try:
    ibuffer = CryptographicBuffer.create_from_byte_array(memoryview(raw_bytes))
    print(f"   IBuffer created: {ibuffer}")
    print(f"   IBuffer type: {type(ibuffer)}")
except Exception as e:
    print(f"   IBuffer error: {e}")
    exit(1)

# Step 2: Check SoftwareBitmap signature
print("\n2. Checking SoftwareBitmap.create_copy_from_buffer...")
print(f"   Signature: {SoftwareBitmap.create_copy_from_buffer.__doc__}")

# Step 3: Try creating bitmap with original params (buffer, format, width, height, alpha)
print("\n3. Testing parameter orders...")
try:
    bitmap = SoftwareBitmap.create_copy_from_buffer(
        ibuffer,
        BitmapPixelFormat.BGRA8,
        width,
        height,
        BitmapAlphaMode.PREMULTIPLIED
    )
    print(f"   Original order SUCCESS: {bitmap}")
except Exception as e:
    print(f"   Original order FAILED: {e}")

# Try with 4 params (no alpha)
try:
    bitmap = SoftwareBitmap.create_copy_from_buffer(
        ibuffer,
        BitmapPixelFormat.BGRA8,
        width,
        height
    )
    print(f"   4-param (no alpha) SUCCESS: {bitmap}")
except Exception as e:
    print(f"   4-param (no alpha) FAILED: {e}")

# Try with different order
try:
    bitmap = SoftwareBitmap.create_copy_from_buffer(
        ibuffer,
        BitmapPixelFormat.BGRA8,
        height,
        width,
        BitmapAlphaMode.PREMULTIPLIED
    )
    print(f"   Swapped w/h SUCCESS: {bitmap}")
except Exception as e:
    print(f"   Swapped w/h FAILED: {e}")
