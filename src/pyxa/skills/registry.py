"""
PyXA Skill Registry

Allows Python functions to be exposed as "Skills" (Tools) to the LLM.
Uses a decorator-based registration system.
"""

import inspect
import json
from dataclasses import dataclass, field
from typing import Callable, Dict, Any, List, Optional
import functools

# Global registry singleton
_REGISTRY = {}

@dataclass
class Skill:
    name: str
    func: Callable
    description: str
    schema: Dict[str, Any]
    is_safe: bool = False  # If True, can be auto-run without strict approval (context dependent)

class SkillRegistry:
    """Singleton to manage available tools."""
    
    @staticmethod
    def register(name: str, description: str, safe: bool = False):
        """Decorator to register a function as a skill."""
        def decorator(func):
            # Inspect function signature to generate JSON schema
            sig = inspect.signature(func)
            params = {}
            required = []
            
            for param_name, param in sig.parameters.items():
                if param_name == "self": continue
                
                # Determine type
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
                
                params[param_name] = {
                    "type": param_type
                }
                
                if param.default == inspect.Parameter.empty:
                    required.append(param_name)
                    
            schema = {
                "type": "function",
                "function": {
                    "name": name,
                    "description": description,
                    "parameters": {
                        "type": "object",
                        "properties": params,
                        "required": required
                    }
                }
            }
            
            _REGISTRY[name] = Skill(
                name=name,
                func=func,
                description=description,
                schema=schema,
                is_safe=safe
            )
            
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)
            return wrapper
        return decorator

    @staticmethod
    def get_skill(name: str) -> Optional[Skill]:
        return _REGISTRY.get(name)

    @staticmethod
    def get_all_skills() -> Dict[str, Skill]:
        return _REGISTRY

    @staticmethod
    def get_tool_definitions() -> List[Dict[str, Any]]:
        """Returns the list of tool definitions for the LLM system prompt."""
        return [skill.schema for skill in _REGISTRY.values()]

    @staticmethod
    def execute_skill(name: str, args: Dict[str, Any]) -> Any:
        skill = _REGISTRY.get(name)
        if not skill:
            raise ValueError(f"Skill '{name}' not found.")
        return skill.func(**args)

# Expose cleaner import API
register_skill = SkillRegistry.register
