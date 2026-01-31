"""
Joke of the Day Skill
"""

__manifest__ = {
    "name": "Joke of the Day",
    "description": "Fetches a random joke.",
    "version": "1.0.0",
    "author": "PyXA Builder"
}

from pyxa.skills.openclaw import openclaw_action
import random

JOKES = [
    "Why do python programmers prefer dark mode? Because light attracts bugs.",
    "How many programmers does it take to change a light bulb? None, that's a hardware problem.",
    "I would tell you a UDP joke, but you might not get it.",
    "There are 10 types of people in the world: Those who understand binary, and those who don't."
]

@openclaw_action("get_joke_of_day", description="Get a random programming joke")
def get_joke_of_day() -> dict:
    """Returns a random joke."""
    return {
        "joke": random.choice(JOKES),
        "category": "programming"
    }
