# Godot Avatar Architecture
## "Paimon-style" Floating Kinematics

### 1. Scene Tree Structure

The avatar is structured to value separate concerns: Physics vs Visuals.

```text
Node3D (Root) [AvatarRoot]
├── Node (Scripts)
│   └── ZMQSubscriber (godot_scripts/ZMQSubscriber.gd)
│       └── Connects signals -> AnimationTree / Mesh
├── Node3D (Pivot) [FloatingPoint]
│   ├── Script: godot_scripts/FloatingController.gd
│   └── Description: Handles the Sine-Wave hovering and Velocity Tilt.
│   └── Children follow this floating motion.
│
└── Node3D (Visuals/SpringBone)
    ├── MeshInstance3D (The Character Model)
    │   └── Skeleton3D
    │       └── ...bones...
    └── AnimationPlayer (Mouth/Expression control)
```

### 2. Logic Flow

1.  **PyXA Core** sends JSON: `{'emotion': 'happy', 'speaking': true}` via TCP 5555.
2.  **ZMQSubscriber**:
    *   Receives message.
    *   Emits signal `speech_state_changed(true)`.
    *   Directly calls `AnimationPlayer.play("mouth_flap_loop")` if assigned.
3.  **FloatingController**:
    *   `_process(delta)` runs every frame.
    *   Calculates `sin(time)` for breathing Y-offset.
    *   Detects if the Root Node moved (via `global_position`).
    *   Applies `rotation.z` tilt to the Pivot based on horizontal velocity.

### 3. Kinematics

The math used in `FloatingController.gd`:
*   **Hover**: `y = bias + sin(t * 2.5) * 0.15`
*   **Tilt**: `rot_z = lerp(rot_z, -velocity.x * 0.5, delta * 8.0)`

This creates a "laggy", weightless feeling characteristic of floating sidekick characters (like Paimon).
