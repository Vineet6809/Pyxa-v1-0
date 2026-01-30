"""
PyXA Launcher

Run this script to start the PyXA Digital Operator.
"""

import sys
import os
import sys

# MKL/OMP Fixes for memory stability
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from pyxa.main import main

if __name__ == "__main__":
    print("[PyXA] Initializing Digital Operator...")
    main()
