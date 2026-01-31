# -*- mode: python ; coding: utf-8 -*-

"""
PyXA PyInstaller Spec File
Compiles the "Digital Operator" into a standalone Windows executable.
"""

import sys
import os
from PyInstaller.utils.hooks import collect_all

block_cipher = None

# -----------------------------------------------------------------------------
# Dependency Analysis
# -----------------------------------------------------------------------------
# Collect complex packages that PyInstaller often misses
datas = []
binaries = []
hiddenimports = [
    # Core
    "pyxa",
    "pyxa.core.agent_loop",
    "pyxa.skills.registry",
    
    # UI
    "PyQt6",
    "qfluentwidgets",
    
    # WinRT / Hardware
    "winrt",
    "winsdk",
    "winrt.windows.media.ocr",
    "winrt.windows.graphics.imaging",
    "winrt.windows.storage.streams",
    "winrt.windows.security.cryptography",
    "winrt.windows.media.speechsynthesis",
    "winrt.windows.media.playback",
    
    # AI / Brain
    "realtime_stt", # User requested lowercase
    "RealtimeSTT",  # Actual package
    "llama_cpp",
    "pyaudiowpatch",
    "textblob",
    "lancedb",
    "duckduckgo_search",
    "pyautogui",
    "pynput",
    "mss",
    "numpy",
    "PIL",
]

# Collect data for robust packages
tmp_ret = collect_all('qfluentwidgets')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

tmp_ret = collect_all('textblob')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

tmp_ret = collect_all('RealtimeSTT')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

tmp_ret = collect_all('rdflib')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

# Add local assets
datas += [
    ('src/pyxa/assets', 'pyxa/assets'),
    ('godot', 'godot'),   # Include Godot project source/export? 
                          # Ideally user exports Godot to 'godot_bin' and we bundle that.
                          # For now, bundling the project folder for reference.
    ('data/memory', 'data/memory'), # Default memory structure
]

# -----------------------------------------------------------------------------
# Analysis
# -----------------------------------------------------------------------------
a = Analysis(
    ['run.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=['scripts/hooks'],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tensorboard', 'matplotlib', 'tkinter', 'notebook', 'scipy.io', 'scipy.sparse', 'webrtcvad'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# -----------------------------------------------------------------------------
# Archive
# -----------------------------------------------------------------------------
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# -----------------------------------------------------------------------------
# EXE (Single File)
# -----------------------------------------------------------------------------
# We use onefile=False (onedir) generally for faster startup and easier debugging,
# but user requested "standalone executable".
# 'onefile=True' unpacks to temp, which can be slow for large AI apps.
# 'console=True' for debugging (can be False for production).

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='pyxa',
    debug=True,  # Set to False for production
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True, # Keep console for logs in this dev phase
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='src/pyxa/assets/icon.ico', # Assuming icon exists, else remove
)

# -----------------------------------------------------------------------------
# COLLECT (Directory Mode - Recommended for PyXA)
# -----------------------------------------------------------------------------
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='pyxa',
)
