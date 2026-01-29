# PyXA Godot Sidecar

This directory will contain the Godot 4 project for the avatar rendering.

## Purpose

The Godot sidecar is a separate process that:
- Renders the 3D "Genshin-style" avatar with per-pixel transparency
- Handles mouse passthrough via `DisplayServer.window_set_mouse_passthrough()`
- Plays animations and updates facial blendshapes
- Communicates with Python via ZeroMQ (127.0.0.1:5555)

## Setup (Future)

1. Install Godot 4.x
2. Open this directory as a Godot project
3. The project will be configured for:
   - Transparent background
   - Borderless window
   - VRM avatar import via godot-vrm plugin

## IPC Protocol

Receives JSON commands from Python:
```json
{"action": "play_animation", "name": "WAVE"}
{"action": "set_emotion", "emotion": "HAPPY"}
{"action": "look_at", "x": 500, "y": 300}
```

⚠️ This is a placeholder. Avatar implementation requires BUILDER role.
