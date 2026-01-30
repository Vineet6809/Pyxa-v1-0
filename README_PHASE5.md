# Phase 5: Skills & Avatar Setup

## Godot Avatar Setup

### Prerequisites
1. **Godot 4.2+** (Standard Version) - [Download](https://godotengine.org/download)
2. **Optional**: Godot-ZMQ GDExtension for IPC (fallback uses raw TCP)

### Importing the Project

1. Open **Godot Engine**
2. Click **Import**
3. Navigate to `PyXA-v1/godot/` folder
4. Select `project.godot`
5. Click **Import & Edit**

### Project Structure
```
godot/
├── project.godot      # Main project config
├── main.tscn          # Avatar scene
../godot_scripts/
├── FloatingController.gd  # Paimon-like hover physics
└── ZMQSubscriber.gd       # IPC listener
```

### Running the Avatar

**Option A: From Godot Editor**
- Press F5 or click Play

**Option B: From Python**
```bash
python scripts/run_avatar.py
```

### Exporting (Production)
1. Project → Export → Windows Desktop
2. Export to: `src/pyxa/assets/avatar/PyXA_Avatar.exe`
3. PyXA will auto-detect the exported binary

---

## Skill System

### Registering a Skill
```python
from pyxa.skills.registry import register_skill

@register_skill(name="open_app", description="Opens an application by name")
def open_app(app_name: str) -> str:
    import subprocess
    subprocess.Popen(app_name, shell=True)
    return f"Opened {app_name}"
```

### How It Works
1. Skills are auto-injected into the LLM System Prompt
2. LLM outputs `{"action": "call_tool", "params": {"tool_name": "open_app", "args": {"app_name": "notepad"}}}`
3. `ExecutionEngine` invokes the registered function
4. Result is returned for verification

---

## Changelog Summary
- Godot project files materialized
- `@register_skill` decorator system
- Dynamic tool injection in LLM prompts
- `call_tool` action support in agent loop
