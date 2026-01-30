# PyXA Avatar Architecture (Godot 4)

## Overview
The PyXA Avatar runs in a separate Godot 4 process ("Sidecar") and communicates with the Python brain via ZeroMQ (TCP/5555).

## Prerequisites
1.  **Godot 4.x** (Standard Version).
2.  **Godot-ZMQ Addon**: You typically need a GDExtension for ZMQ (e.g., `godot-zmq`).
    *   *Fallback*: If you cannot install the addon, you must modify `src/pyxa/ipc/godot_bridge.py` to use `socket` (Raw TCP) instead of `zmq`, and update `ZMQSubscriber.gd` to use `StreamPeerTCP`.

## Scene Tree Setup

Create a new 3D Scene in Godot:

```text
Root (Node3D) "AvatarRoot"
├── IPC_Manager (Node)          <-- Attach godot_scripts/ZMQSubscriber.gd
├── FloatingAnchor (Node3D)     <-- Attach godot_scripts/FloatingController.gd
│   └── AvatarModel (Node3D/GLTF)
│       └── Skeleton3D
│           ├── MeshInstance3D
│           └── SpringBone/PhysicsBones (Optional for hair/cloth)
├── WorldEnvironment (Glow/Bloom)
└── Camera3D
```

## detailed Wiring

### 1. IPC Manager (`ZMQSubscriber.gd`)
This node listens to Python. Connect its signals to the controller:

- `state_updated` -> `FloatingController.set_speed()` (e.g., Idle=2.0, Thinking=5.0)
- `emotion_changed` -> `AvatarModel` (Trigger BlendShapes)
- `animation_triggered` -> `AnimationPlayer.play()`

### 2. Floating Controller (`FloatingController.gd`)
This script handles the "Paimon-like" physics-less hovering.

- **Parameters**:
    - `Hover Speed`: 2.0 (Idle), 4.0 (Happy)
    - `Hover Amplitude`: 0.5
    - `Tilt Amount`: 0.3 (Radians)
- **Transform**:
    - Ensure `AvatarModel` is a **child** of this node.
    - The script rotates `self`, so the child model mimics the tilt.

## Exporting & Running
1.  Export the project as a Windows Desktop App (e.g., `PyXA_Avatar.exe`).
2.  Place it in `src/pyxa/assets/avatar/`.
3.  PyXA will auto-launch it (Planned Phase 5 Feature).
