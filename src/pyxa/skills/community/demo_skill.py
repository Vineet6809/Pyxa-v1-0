"""
---
name: Demo Skill
author: PyXA Builder
version: 1.0.0
description: A demo skill to verify the loader.
permissions:
  - internet
---
"""
from pyxa.skills.registry import register_skill

@register_skill("demo_hello", description="Say hello from the demo skill")
def demo_hello(name: str) -> str:
    return f"Hello, {name}! This is the demo skill v1.0.0"
