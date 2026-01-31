"""
PyXA PWA Scanner - Native Windows Shortcut Resolver.

Locates installed Progressive Web Apps (PWAs) by scanning the Windows Start Menu.
Extracts the full launch command (including --app-id) from .lnk files.

Dependencies:
    - pywin32 (win32com.client)
"""

import os
import glob
from typing import Optional
from pathlib import Path

try:
    import win32com.client
    WIN32_AVAILABLE = True
except ImportError:
    WIN32_AVAILABLE = False
    print("[UTILS] ⚠️ pywin32 not installed. PWA scanning disabled.")

def get_pwa_command(app_name: str) -> Optional[str]:
    """
    Find the launch command for a PWA by name.
    
    Scans:
    - %APPDATA%/Microsoft/Windows/Start Menu/Programs/Chrome Apps
    - %APPDATA%/Microsoft/Windows/Start Menu/Programs/Edge Apps
    
    Args:
        app_name: Partial name of the app (e.g., "YouTube").
        
    Returns:
        Full command string (e.g., '"...chrome_proxy.exe" --app-id=...') OR None.
    """
    if not WIN32_AVAILABLE:
        return None
        
    app_data = os.environ.get("APPDATA", "")
    if not app_data:
        return None
        
    base_menu = Path(app_data) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    
    # Common PWA locations
    search_paths = [
        base_menu / "Chrome Apps",
        base_menu / "Brave Apps",
        base_menu / "Apps",  # Often Edge apps end up here or root
        base_menu  # Sometimes directly in Programs
    ]
    
    # Also check Edge specific if separate
    # Edge apps are often just in "Apps" or "Microsoft Edge"
    
    shell = win32com.client.Dispatch("WScript.Shell")
    
    normalized_query = app_name.lower()
    
    for path in search_paths:
        if not path.exists():
            continue
            
        # Look for .lnk files
        shortcuts = list(path.glob("**/*.lnk"))
        
        for lnk in shortcuts:
            if normalized_query in lnk.name.lower():
                try:
                    shortcut = shell.CreateShortcut(str(lnk))
                    target = shortcut.TargetPath
                    args = shortcut.Arguments
                    
                    # Verify it looks like a browser proxy app
                    # Chrome: chrome_proxy.exe, Edge: msedge_proxy.exe
                    # Or standard chrome.exe/msedge.exe with --app-id
                    lower_target = target.lower()
                    if "proxy.exe" in lower_target or "--app-id" in args:
                        # Construct full command
                        # Quote the target path in case of spaces
                        full_cmd = f'"{target}" {args}'
                        print(f"[PWA] Found match: {lnk.name} -> {full_cmd}")
                        return full_cmd
                        
                except Exception as e:
                    print(f"[PWA] Error reading shortcut {lnk}: {e}")
                    continue
                    
    print(f"[PWA] No PWA found matching: {app_name}")
    return None
