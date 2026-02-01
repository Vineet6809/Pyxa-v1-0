"""
OpenClaw - PyXA Community Skill Loader

The OpenClaw protocol enables drop-in community skill extensions.
Skills are single Python files placed in `skills/community/`.

Security Model:
- Community skills are "UNTRUSTED" by default.
- They are loaded with error isolation (crash one, skip one).
- Phase 14 will add Windows Sandbox execution for ultimate safety.

Skill Format:
```python
# skills/community/my_skill.py

__manifest__ = {
    "name": "My Custom Skill",
    "description": "Does something cool.",
    "version": "1.0.0",
    "author": "Your Name"
}

from pyxa.skills.openclaw import openclaw_action

@openclaw_action("do_cool_thing", description="Does the cool thing")
def do_cool_thing(input_text: str) -> dict:
    return {"result": f"Processed: {input_text}"}
```
"""

import os
import sys
import yaml
import re
import logging
import importlib.util
from pathlib import Path
from typing import Dict, Any, Callable, List, Optional
from dataclasses import dataclass, field

from pyxa.skills.registry import SkillRegistry, _REGISTRY, Skill
from pyxa.security.scanner import SecurityScanner, RiskLevel

logger = logging.getLogger("PyXA.OpenClaw")

# ═══════════════════════════════════════════════════════════════════════════
# DECORATOR
# ═══════════════════════════════════════════════════════════════════════════

def openclaw_action(name: str, description: str = "", safe: bool = False):
    """
    Decorator to mark a function as an OpenClaw action.
    
    This is similar to @register_skill but explicitly marks the function
    as originating from an external community skill.
    
    Args:
        name: Unique skill name (e.g., "community_joke")
        description: Human-readable description for LLM
        safe: If True, can be auto-executed (use with caution!)
    """
    def decorator(func: Callable):
        # Store metadata on the function for later registration
        func._openclaw_meta = {
            "name": name,
            "description": description,
            "safe": safe
        }
        return func
    return decorator


# ═══════════════════════════════════════════════════════════════════════════
# LOADER
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class LoadedSkill:
    """Metadata for a loaded community skill."""
    module_name: str
    manifest: Dict[str, Any]
    actions: List[str] = field(default_factory=list)
    risk_level: str = "LOW"
    flags: List[str] = field(default_factory=list)
    error: Optional[str] = None


class SkillLoader:
    """
    Dynamic loader for community skills.
    
    Scans a directory for .py files, validates their __manifest__,
    and registers any @openclaw_action decorated functions.
    """
    
    def __init__(self):
        self._loaded_skills: Dict[str, LoadedSkill] = {}
        self._scanner = SecurityScanner()
    
    def load_skills(self, directory: str | Path) -> List[LoadedSkill]:
        """
        Load all community skills from the given directory.
        
        Args:
            directory: Path to the community skills folder
            
        Returns:
            List of LoadedSkill objects (including failures with errors)
        """
        directory = Path(directory)
        results: List[LoadedSkill] = []
        
        if not directory.exists():
            logger.warning(f"[OpenClaw] Community skills directory not found: {directory}")
            return results
        
        # Scan for .py files (exclude __init__.py)
        skill_files = [f for f in directory.glob("*.py") if f.name != "__init__.py"]
        
        logger.info(f"[OpenClaw] Found {len(skill_files)} skill files in {directory}")
        
        for skill_path in skill_files:
            result = self._load_single_skill(skill_path)
            results.append(result)
            self._loaded_skills[result.module_name] = result
        
        return results
    
    def _load_single_skill(self, path: Path) -> LoadedSkill:
        """
        Load a single skill file with full error isolation.
        
        Any exception during load is caught and logged,
        preventing one bad skill from crashing the agent.
        """
        module_name = path.stem
        result = LoadedSkill(module_name=module_name, manifest={})
        
        try:
             # 1. Static Security Scan
            scan_result = self._scanner.scan_file(str(path))
            result.risk_level = scan_result.risk_level.value
            result.flags = scan_result.flags
            
            if scan_result.risk_level == RiskLevel.HIGH:
                msg = f"Security Block (High Risk): {scan_result.flags}"
                logger.error(f"[OpenClaw] ⛔ {module_name}: {msg}")
                result.error = msg
                return result
                
            if scan_result.risk_level == RiskLevel.MEDIUM:
                logger.warning(f"[OpenClaw] ⚠ {module_name} is Medium Risk: {scan_result.flags}")

            # 2. Dynamic import using importlib
            spec = importlib.util.spec_from_file_location(
                f"openclaw.{module_name}", 
                path
            )
            if spec is None or spec.loader is None:
                raise ImportError(f"Cannot load spec for {path}")
            
            module = importlib.util.module_from_spec(spec)
            sys.modules[f"openclaw.{module_name}"] = module
            
            # Execute the module (this runs decorators)
            spec.loader.exec_module(module)
            
            # 3. Validate __manifest__ (or parse YAML frontmatter)
            if hasattr(module, "__manifest__"):
                manifest = getattr(module, "__manifest__")
            else:
                # Attempt to parse YAML frontmatter from module docstring
                docstring = module.__doc__
                if docstring:
                    try:
                        pattern = r'^\s*---\n(.*?)\n---\s*$'
                        match = re.search(pattern, docstring, re.DOTALL | re.MULTILINE)
                        if match:
                            yaml_text = match.group(1)
                            manifest = yaml.safe_load(yaml_text)
                            logger.info(f"[OpenClaw] Parsed YAML frontmatter for {module_name}")
                        else:
                             # Try relaxed pattern (start of docstring)
                             if docstring.strip().startswith("---"):
                                 parts = docstring.split("---")
                                 if len(parts) >= 3:
                                     manifest = yaml.safe_load(parts[1])
                                 else:
                                     raise ValueError("Invalid frontmatter format")
                             else:
                                 raise ValueError("No __manifest__ or frontmatter found")
                    except Exception as e:
                        raise ValueError(f"Failed to parse frontmatter: {e}")
                else:
                    raise ValueError("No __manifest__ or docstring found")

            if not isinstance(manifest, dict):
                raise ValueError("__manifest__ must be a dictionary")
            
            if "name" not in manifest:
                raise ValueError("__manifest__ missing 'name' key")
            
            result.manifest = manifest
            logger.info(f"[OpenClaw] Loaded manifest: {manifest.get('name')}")
            
            # 4. Find and register @openclaw_action decorated functions
            for attr_name in dir(module):
                obj = getattr(module, attr_name)
                if callable(obj) and hasattr(obj, "_openclaw_meta"):
                    meta = obj._openclaw_meta
                    self._register_action(obj, meta)
                    result.actions.append(meta["name"])
            
            logger.info(f"[OpenClaw] ✓ Skill '{module_name}' loaded with {len(result.actions)} actions")
            
        except Exception as e:
            error_msg = f"Failed to load skill '{module_name}': {e}"
            logger.error(f"[OpenClaw] ✗ {error_msg}")
            result.error = str(e)
        
        return result
    
    def _register_action(self, func: Callable, meta: Dict[str, Any]) -> None:
        """
        Register an OpenClaw action into the main SkillRegistry.
        
        Uses the existing registry infrastructure but marks the source.
        """
        import inspect
        
        name = meta["name"]
        description = meta.get("description", "Community skill action")
        safe = meta.get("safe", False)
        
        # Generate schema (similar to SkillRegistry.register)
        sig = inspect.signature(func)
        params = {}
        required = []
        
        for param_name, param in sig.parameters.items():
            if param_name == "self":
                continue
            
            param_type = "string"
            if param.annotation == int:
                param_type = "integer"
            elif param.annotation == bool:
                param_type = "boolean"
            elif param.annotation == float:
                param_type = "number"
            elif param.annotation == list:
                param_type = "array"
            elif param.annotation == dict:
                param_type = "object"
            
            params[param_name] = {"type": param_type}
            
            if param.default == inspect.Parameter.empty:
                required.append(param_name)
        
        schema = {
            "type": "function",
            "function": {
                "name": name,
                "description": f"[COMMUNITY] {description}",
                "parameters": {
                    "type": "object",
                    "properties": params,
                    "required": required
                }
            }
        }
        
        # Register into global registry
        _REGISTRY[name] = Skill(
            name=name,
            func=func,
            description=f"[COMMUNITY] {description}",
            schema=schema,
            is_safe=safe
        )
        
        logger.info(f"[OpenClaw] Registered action: {name}")
    
    def get_loaded_skills(self) -> Dict[str, LoadedSkill]:
        """Return all loaded skill metadata."""
        return self._loaded_skills


# ═══════════════════════════════════════════════════════════════════════════
# MODULE SINGLETON
# ═══════════════════════════════════════════════════════════════════════════

skill_loader = SkillLoader()


def load_community_skills(directory: str | Path = None) -> List[LoadedSkill]:
    """
    Convenience function to load community skills.
    
    Args:
        directory: Path to community skills folder. 
                   Defaults to `skills/community/` relative to project root.
    """
    if directory is None:
        # Default path relative to this file's location (src/pyxa/skills/community)
        directory = Path(__file__).parent / "community"
    
    return skill_loader.load_skills(directory)


__all__ = [
    "openclaw_action",
    "SkillLoader",
    "skill_loader",
    "load_community_skills",
    "LoadedSkill"
]
