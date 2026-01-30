"""
PyXA Web Skills - Browser and Search Integration

Implements the "Native-First" Launcher Strategy:
1. Try to open as Native App (PWA/UWP/Win32)
2. Fallback to Direct URL (if it looks like a URL)
3. Fallback to Google/DuckDuckGo Search
"""

import webbrowser
from typing import Dict, Any, List
from duckduckgo_search import DDGS

from pyxa.skills.registry import register_skill
from pyxa.skills.launcher import get_registry

@register_skill(
    name="open_url",
    description="Open a specific URL in the default browser.",
    safe=False
)
def skill_open_url(url: str) -> Dict[str, Any]:
    """Open a URL."""
    try:
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
            
        webbrowser.open(url)
        return {"success": True, "url": url, "action": "browser_open"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@register_skill(
    name="web_search",
    description="Search the web using DuckDuckGo.",
    safe=True
)
def skill_web_search(query: str, max_results: int = 5) -> Dict[str, Any]:
    """Perform a web search."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        return {
            "success": True,
            "query": query,
            "results": results
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@register_skill(
    name="smart_launch",
    description="Master Launcher: Opens App if installed, else URL, else Search. Use this for general 'Open X' requests.",
    safe=False
)
def skill_smart_launch(query: str) -> Dict[str, Any]:
    """
    Intelligent launch router.
    Strategy: Native App -> URL -> Web Search
    """
    # 1. Try Native App Registry
    registry = get_registry()
    app = registry.find_app(query)
    
    if app:
        print(f"[SMART_LAUNCH] Found native app: {app.name}")
        success = registry.launch(app)
        return {
            "success": success,
            "type": "native_app",
            "name": app.name,
            "details": f"Launched {app.name} (PWA: {app.is_pwa})"
        }
        
    # 2. Try URL (Heuristic)
    # If it looks like a domain (e.g., "github.com", "notion.so")
    if "." in query and " " not in query:
        print(f"[SMART_LAUNCH] Detected URL pattern: {query}")
        return skill_open_url(query)
        
    # 3. Fallback to Web Search (or "I'll just Google that")
    # Actually, for "Launch" intent, we might want to try opening it as a .com
    # But usually "Open X" means "Search X" if not installed.
    # Let's try opening as .com first for common names
    common_tlds = [".com", ".net", ".org", ".io", ".ai"]
    if not any(query.endswith(tld) for tld in common_tlds):
        potential_url = f"{query}.com"
        # Only do this blindly if it's a single word
        if " " not in query:
             print(f"[SMART_LAUNCH] Falling back to URL guess: {potential_url}")
             return skill_open_url(potential_url)
    
    # 4. Final Fallback: Web Search
    print(f"[SMART_LAUNCH] Falling back to Web Search: {query}")
    return skill_web_search(query)

__all__ = ["skill_open_url", "skill_web_search", "skill_smart_launch"]
