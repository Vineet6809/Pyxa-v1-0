"""
PyXA App Launcher - AUMID-Based Application Discovery & Launch

ARCHITECTURAL PURPOSE (ARCHITECT Role):
This module provides a robust application launcher that PREFERS:
1. PWAs (Progressive Web Apps) installed via Edge/Chrome/Brave
2. UWP Apps (Windows Store apps)
3. Traditional Win32 executables

The key insight is that Windows assigns AUMIDs (Application User Model IDs)
to all Start Menu shortcuts. By using `Get-StartApps` and `Start-Process`
with the `shell:AppsFolder` protocol, we can:
- Launch PWAs as standalone windows (not browser tabs)
- Launch UWP apps correctly
- Provide a unified interface for all app types

References:
- MS Docs: Application User Model IDs
- PowerShell: Get-StartApps cmdlet
"""

import subprocess
import re
import json
from typing import Dict, Optional, List, Any
from dataclasses import dataclass
from pathlib import Path

from pyxa.skills.registry import register_skill


@dataclass
class AppInfo:
    """Metadata for a discovered application."""
    name: str
    app_id: str  # AUMID or executable path
    is_pwa: bool = False
    is_uwp: bool = False


class AppRegistry:
    """
    Discovers and manages installed applications on Windows.
    
    Uses PowerShell's Get-StartApps to enumerate all apps visible
    in the Start Menu, including PWAs and UWP apps.
    
    Design Principles:
    - Lazy Loading: Apps are discovered on first access.
    - Fuzzy Matching: Apps can be found by partial name.
    - PWA Priority: PWAs are preferred over browser fallback.
    """
    
    # Cache file for faster startup
    CACHE_PATH = Path("data/app_registry_cache.json")
    
    def __init__(self):
        self._apps: Dict[str, AppInfo] = {}
        self._loaded = False
    
    @property
    def apps(self) -> Dict[str, AppInfo]:
        """Lazy-load apps on first access."""
        if not self._loaded:
            self.refresh_apps()
        return self._apps
    
    def refresh_apps(self) -> Dict[str, AppInfo]:
        """
        Refresh the application registry using Get-StartApps.
        
        Runs PowerShell to enumerate all Start Menu entries and
        parses them into a searchable dictionary.
        
        Returns:
            Dictionary mapping normalized names to AppInfo objects.
        """
        print("[LAUNCHER] Refreshing app registry...")
        
        try:
            # PowerShell command to get all Start Menu apps
            # Using ConvertTo-Json for reliable parsing
            ps_command = (
                "Get-StartApps | "
                "Select-Object Name, AppID | "
                "ConvertTo-Json -Compress"
            )
            
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_command],
                capture_output=True,
                text=True,
                timeout=30,
                encoding='utf-8',
                errors='replace'
            )
            
            if result.returncode != 0:
                print(f"[LAUNCHER] PowerShell error: {result.stderr}")
                return self._apps
            
            # Parse JSON output
            apps_data = json.loads(result.stdout)
            
            # Handle single app case (PowerShell returns object not array)
            if isinstance(apps_data, dict):
                apps_data = [apps_data]
            
            self._apps.clear()
            
            for app in apps_data:
                name = app.get("Name", "")
                app_id = app.get("AppID", "")
                
                if not name or not app_id:
                    continue
                
                # Normalize the name for lookup
                normalized = self._normalize_name(name)
                
                # Detect app type
                is_pwa = self._is_pwa(app_id)
                is_uwp = self._is_uwp(app_id)
                
                self._apps[normalized] = AppInfo(
                    name=name,
                    app_id=app_id,
                    is_pwa=is_pwa,
                    is_uwp=is_uwp
                )
            
            self._loaded = True
            print(f"[LAUNCHER] Discovered {len(self._apps)} apps")
            
            # Cache for faster startup
            self._save_cache()
            
            return self._apps
            
        except subprocess.TimeoutExpired:
            print("[LAUNCHER] PowerShell timeout")
            return self._apps
        except json.JSONDecodeError as e:
            print(f"[LAUNCHER] JSON parse error: {e}")
            return self._apps
        except Exception as e:
            print(f"[LAUNCHER] Refresh error: {e}")
            return self._apps
    
    def _normalize_name(self, name: str) -> str:
        """Normalize app name for fuzzy matching."""
        # Lowercase, remove special chars, collapse whitespace
        normalized = name.lower()
        normalized = re.sub(r'[^\w\s]', '', normalized)
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        return normalized
    
    def _is_pwa(self, app_id: str) -> bool:
        """Check if the app is a PWA (installed via browser)."""
        pwa_indicators = [
            "_crx_",           # Chrome/Edge extension/PWA
            "MSEdge",          # Edge PWA
            "Brave._crx_",     # Brave PWA
            "Chrome._crx_",    # Chrome PWA
        ]
        return any(indicator in app_id for indicator in pwa_indicators)
    
    def _is_uwp(self, app_id: str) -> bool:
        """Check if the app is a UWP/Store app."""
        # UWP apps have Package Family Name format
        # e.g., "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"
        return "!" in app_id and "_" in app_id and not self._is_pwa(app_id)
    
    def find_app(self, query: str) -> Optional[AppInfo]:
        """
        Find an app by partial name match.
        
        Searches with priority:
        1. Exact match
        2. Starts with query
        3. Contains query (prefer shorter names)
        4. PWAs over browser-based
        
        Args:
            query: App name to search for.
            
        Returns:
            AppInfo if found, None otherwise.
        """
        query_normalized = self._normalize_name(query)
        
        # Exact match
        if query_normalized in self.apps:
            return self.apps[query_normalized]
        
        # Partial matches with scoring
        candidates = []
        for name, app_info in self.apps.items():
            score = 0
            
            if name == query_normalized:
                score = 100
            elif name.startswith(query_normalized):
                score = 80
            elif query_normalized in name:
                score = 60
            else:
                continue
            
            # Boost PWAs (they're standalone)
            if app_info.is_pwa:
                score += 10
            
            # Prefer shorter names (more likely to be the main app)
            score -= len(name) // 10
            
            candidates.append((score, app_info))
        
        if candidates:
            candidates.sort(key=lambda x: -x[0])
            return candidates[0][1]
        
        return None
    
    def launch(self, app_info: AppInfo) -> bool:
        """
        Launch an application by its AUMID.
        
        Uses the shell:AppsFolder protocol which works for:
        - PWAs (opens as standalone window)
        - UWP apps
        - Traditional shortcuts
        
        Args:
            app_info: The app to launch.
            
        Returns:
            True if launch command succeeded.
        """
        try:
            # The magic: shell:AppsFolder\{AUMID} launches any Start Menu app
            shell_path = f"shell:AppsFolder\\{app_info.app_id}"
            
            subprocess.Popen(
                ["explorer.exe", shell_path],
                shell=False,
                creationflags=subprocess.DETACHED_PROCESS
            )
            
            print(f"[LAUNCHER] Launched: {app_info.name}")
            return True
            
        except Exception as e:
            print(f"[LAUNCHER] Launch error: {e}")
            return False
    
    def _save_cache(self):
        """Save registry to cache file."""
        try:
            self.CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            cache_data = {
                name: {
                    "name": info.name,
                    "app_id": info.app_id,
                    "is_pwa": info.is_pwa,
                    "is_uwp": info.is_uwp
                }
                for name, info in self._apps.items()
            }
            self.CACHE_PATH.write_text(json.dumps(cache_data, indent=2))
        except Exception as e:
            print(f"[LAUNCHER] Cache save error: {e}")
    
    def _load_cache(self) -> bool:
        """Load registry from cache file."""
        try:
            if self.CACHE_PATH.exists():
                cache_data = json.loads(self.CACHE_PATH.read_text())
                self._apps = {
                    name: AppInfo(**info)
                    for name, info in cache_data.items()
                }
                self._loaded = True
                print(f"[LAUNCHER] Loaded {len(self._apps)} apps from cache")
                return True
        except Exception as e:
            print(f"[LAUNCHER] Cache load error: {e}")
        return False


# ═══════════════════════════════════════════════════════════════════════════
# SINGLETON INSTANCE
# ═══════════════════════════════════════════════════════════════════════════
_registry: Optional[AppRegistry] = None


def get_registry() -> AppRegistry:
    """Get or create the singleton AppRegistry."""
    global _registry
    if _registry is None:
        _registry = AppRegistry()
    return _registry


# ═══════════════════════════════════════════════════════════════════════════
# REGISTERED SKILLS (Exposed to LLM)
# ═══════════════════════════════════════════════════════════════════════════

@register_skill(
    name="open_app",
    description="Open an application by name. Prefers PWAs and standalone apps over browser tabs.",
    safe=False  # Launches processes
)
def skill_open_app(app_name: str) -> Dict[str, Any]:
    """
    Launch an application by name.
    
    Searches for the best match and launches using AUMID.
    PWAs are preferred as they open as standalone windows.
    """
    registry = get_registry()
    app = registry.find_app(app_name)
    
    if not app:
        return {
            "success": False,
            "error": f"App not found: {app_name}",
            "suggestion": "Try refreshing the app registry or use a different name."
        }
    
    success = registry.launch(app)
    
    return {
        "success": success,
        "app_name": app.name,
        "app_id": app.app_id,
        "is_pwa": app.is_pwa,
        "is_uwp": app.is_uwp
    }


@register_skill(
    name="list_apps",
    description="List all installed applications matching a filter.",
    safe=True
)
def skill_list_apps(filter_query: str = "") -> Dict[str, Any]:
    """List apps matching a query."""
    registry = get_registry()
    
    results = []
    filter_normalized = registry._normalize_name(filter_query) if filter_query else ""
    
    for name, info in registry.apps.items():
        if not filter_normalized or filter_normalized in name:
            results.append({
                "name": info.name,
                "is_pwa": info.is_pwa,
                "is_uwp": info.is_uwp
            })
    
    # Limit results for LLM context
    results = results[:20]
    
    return {
        "success": True,
        "count": len(results),
        "apps": results
    }


@register_skill(
    name="refresh_app_registry",
    description="Refresh the list of installed applications from the system.",
    safe=True
)
def skill_refresh_apps() -> Dict[str, Any]:
    """Refresh the app registry."""
    registry = get_registry()
    apps = registry.refresh_apps()
    
    return {
        "success": True,
        "app_count": len(apps),
        "pwa_count": sum(1 for a in apps.values() if a.is_pwa),
        "uwp_count": sum(1 for a in apps.values() if a.is_uwp)
    }


# Export
__all__ = [
    "AppInfo",
    "AppRegistry",
    "get_registry",
    "skill_open_app",
    "skill_list_apps",
    "skill_refresh_apps",
]
