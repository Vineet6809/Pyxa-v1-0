"""
PyXA Filesystem Skills - Basic File Operations

These skills give the Agent the ability to read, write, and list files.
Restricted to safe directories by policy (enforced by OS permissions).
"""

import os
from pathlib import Path
from typing import Dict, Any, List

from pyxa.skills.registry import register_skill

@register_skill(
    name="list_files",
    description="List files in a directory.",
    safe=True
)
def skill_list_files(path: str = ".") -> Dict[str, Any]:
    """List contents of a directory."""
    try:
        p = Path(path).resolve()
        if not p.exists():
            return {"success": False, "error": "Path does not exist"}
        
        items = []
        for item in p.iterdir():
            items.append({
                "name": item.name,
                "type": "dir" if item.is_dir() else "file",
                "size": item.stat().st_size if item.is_file() else 0
            })
            
        return {
            "success": True,
            "path": str(p),
            "items": items[:50]  # Limit to prevent context overflow
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@register_skill(
    name="read_file",
    description="Read the contents of a text file.",
    safe=True
)
def skill_read_file(path: str, max_chars: int = 5000) -> Dict[str, Any]:
    """Read a file's content."""
    try:
        p = Path(path).resolve()
        if not p.exists():
            return {"success": False, "error": "File not found"}
        
        text = p.read_text(encoding='utf-8', errors='replace')
        truncated = len(text) > max_chars
        
        return {
            "success": True,
            "content": text[:max_chars],
            "truncated": truncated,
            "total_chars": len(text)
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@register_skill(
    name="write_file",
    description="Write content to a file. Overwrites existing files.",
    safe=False
)
def skill_write_file(path: str, content: str) -> Dict[str, Any]:
    """Write content to a file."""
    try:
        p = Path(path).resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding='utf-8')
        return {
            "success": True,
            "path": str(p),
            "bytes_written": len(content)
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

__all__ = ["skill_list_files", "skill_read_file", "skill_write_file"]
