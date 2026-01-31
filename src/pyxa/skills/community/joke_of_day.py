"""
Joke of the Day Skill

A simple skill that tells programming jokes directly.
"""

__manifest__ = {
    "name": "Joke of the Day",
    "description": "Tells a random programming joke.",
    "version": "1.0.1",
    "author": "PyXA Builder"
}

import random
from pyxa.skills.registry import register_skill

JOKES = [
    "Why do Python programmers prefer dark mode? Because light attracts bugs.",
    "How many programmers does it take to change a light bulb? None, that's a hardware problem.",
    "I would tell you a UDP joke, but you might not get it.",
    "There are 10 types of people in the world: Those who understand binary, and those who don't.",
    "Why do programmers always mix up Halloween and Christmas? Because Oct 31 == Dec 25.",
    "A SQL query walks into a bar, approaches two tables, and asks... 'Can I join you?'",
]

@register_skill("tell_joke", description="Tell a random programming joke. Use this when the user asks for a joke.")
def tell_joke() -> dict:
    """Returns a random programming joke that PyXA can speak aloud."""
    joke = random.choice(JOKES)
    return {
        "joke": joke,
        "speak": joke  # Signal to agent to speak this text
    }
