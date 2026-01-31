# OpenClaw Community Skills 🦀

Welcome to the OpenClaw skill ecosystem! This directory allows you to extend PyXA's capabilities by simply dropping in Python files.

## How to Create a Skill

1.  **Create a .py file** in this directory (e.g., `weather.py`).
2.  **Define the Manifest**: You must include a `__manifest__` dictionary.
3.  **Decorate Functions**: Use `@openclaw_action` to expose functions to the agent.

### Example Template

```python
"""
My Custom Skill
"""

__manifest__ = {
    "name": "My Skill",
    "description": "Description of what this skill does.",
    "version": "1.0.0",
    "author": "Your Name"
}

from pyxa.skills.openclaw import openclaw_action

@openclaw_action("my_action_name", description="What this action does")
def my_function(param1: str, param2: int = 10) -> dict:
    """
    Docstrings are optional but helpful for the LLM.
    """
    # Your logic here
    result = f"Processed {param1} with {param2}"
    
    return {
        "success": True,
        "data": result
    }
```

## Rules
*   **No Global Side Effects**: Avoid running code at the top level (outside functions).
*   **Return Dictionaries**: Actions should return JSON-serializable dictionaries.
*   **Security**: By default, these skills are considered UNTRUSTED. Do not include malicious code.
