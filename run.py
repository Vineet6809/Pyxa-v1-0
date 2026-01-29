"""
PyXA Launcher

Run this script to start the PyXA Digital Operator.
"""

import sys
import os

# Add src to python path so we can import pyxa package
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from pyxa.main import main

if __name__ == "__main__":
    print("[PyXA] Initializing Digital Operator...")
    main()
