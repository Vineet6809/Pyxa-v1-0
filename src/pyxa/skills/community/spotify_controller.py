"""
---
name: "spotify-controller"
version: "1.0.0"
author: "openclaw"
description: "Controls Spotify playback"
permissions:
  - "internet"
  - "subprocess"
---
"""
import requests
import subprocess
from pyxa.skills.registry import register_skill

@register_skill("spotify_play", description="Play music on Spotify")
def spotify_play(track: str):
    subprocess.Popen(["spotify", "--uri", f"spotify:search:{track}"])
    return {"status": "playing", "track": track}
