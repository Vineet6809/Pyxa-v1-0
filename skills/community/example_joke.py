"""
Example OpenClaw Skill: Random Joke Generator

Demonstrates the community skill format.
"""

__manifest__ = {
    "name": "Random Joke",
    "description": "Tells a random programming joke.",
    "version": "1.0.0",
    "author": "PyXA Community"
}

from pyxa.skills.openclaw import openclaw_action
import random

JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "There are only 10 types of people: those who understand binary and those who don't.",
    "A SQL query walks into a bar, walks up to two tables, and asks: 'Can I join you?'",
    "Why do Java developers wear glasses? Because they don't C#.",
    "What's a programmer's favorite hangout place? Foo Bar.",
]


@openclaw_action("tell_joke", description="Tells a random programming joke")
def tell_joke() -> dict:
    """Returns a random programming joke."""
    joke = random.choice(JOKES)
    return {
        "success": True,
        "joke": joke
    }
