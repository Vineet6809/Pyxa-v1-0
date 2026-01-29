# PyXA Architecture Decisions

## 2026-01-29: Project Initialization

### Decision: Tiered Hybrid Architecture

PyXA adopts a **"Cloud Tools, not Cloud Brain"** architecture where:
- **Local Brain**: Qwen 2.5 3B handles reasoning and function calling
- **Cloud Tools**: DeepSeek-OCR2 and VoxCPM for heavy perception tasks
- **Native APIs**: Windows.Media.Ocr for real-time UI verification

### Technology Stack

| Layer | Component | Justification |
|-------|-----------|---------------|
| GUI | PyQt6 + qfluentwidgets | Native Mica effects, low memory (~50MB vs Electron's 200MB+) |
| Vision (Fast) | winsdk (Windows.Media.Ocr) | Zero RAM overhead, <200ms latency |
| Vision (Deep) | DeepSeek-OCR2 | On-demand loading for document analysis |
| Avatar | Godot 4 Sidecar | Per-pixel transparency, mouse passthrough |
| IPC | ZeroMQ (TCP 127.0.0.1:5555) | Low-latency Python↔Godot messaging |
| Audio | pyaudiowpatch | WASAPI Loopback for system audio capture |

### Design Principles

1. **Truth-First**: Every action is verified by visual feedback
2. **Zero-Sum Memory**: Total RAM budget ~8GB for all AI components
3. **Calm UI**: "Celestial Glassmorphism" theme (#2c435d) - minimal, always-there

### Directory Structure

```
Pyxa-v1/
├── src/pyxa/           # Main Python package
│   ├── core/           # Execution controller, state machine
│   ├── ui/             # PyQt6 components, QSS styles
│   ├── vision/         # OCR wrappers (Windows.Media.Ocr)
│   ├── ipc/            # ZeroMQ bridge to Godot
│   └── voice/          # TTS/STT (Kokoro, Faster-Whisper)
├── godot/              # Avatar sidecar project
├── docs/               # Architecture documentation
└── sandbox/            # Windows Sandbox configurations
```

---

## 2026-01-29: Agent Loop and Safety Layer

### Decision: OODA-V Control Loop

PyXA implements a **Zero-Trust** control paradigm. The LLM is never trusted; the system verifies everything.

```mermaid
graph LR
    O[Observe] --> R[Orient/Reason]
    R --> D[Decide]
    D --> A[Act]
    A --> V[Verify]
    V -->|Success| O
    V -->|Failure| SC[Self-Correct]
    SC --> O
```

#### Loop Phases

| Phase | Responsibility | Implementation |
|-------|----------------|----------------|
| **Observe** | Capture screen state via OCR/hashing | `vision/` module |
| **Orient/Reason** | Process data, identify context | LLM or rule-based |
| **Decide** | Plan next atomic action | LLM function call |
| **Act** | Execute mouse/keyboard action | `core/agent_loop.py` |
| **Verify** | Confirm action succeeded | pHash comparison |

### Decision: Safety Layer Architecture

The safety system has **three tiers**:

1. **Kill Switch** (`Ctrl+Alt+P`): Hardware-level hotkey that instantly halts all execution
2. **KILL_SWITCH_ENGAGED Flag**: Global boolean checked at every loop iteration
3. **Human Override Detection**: (Future) Detect erratic mouse movements indicating user conflict

#### Safety Flow

```python
# Pseudocode for safety check
while agent_running:
    if KILL_SWITCH_ENGAGED:
        suspend_execution()
        notify_user("Agent halted by kill switch")
        break
    
    if not safety_layer.is_safe():
        yield_control()
        continue
    
    execute_ooda_v_cycle()
```

### Decision: ZeroMQ IPC Protocol

The Godot avatar sidecar communicates via ZeroMQ REQ/REP pattern:

- **Endpoint**: `tcp://127.0.0.1:5555`
- **Timeout**: 3 seconds
- **Message Format**: JSON

```json
// Python -> Godot
{"type": "state_update", "state": "OBSERVING", "context": "..."}
{"type": "animation", "action": "play", "name": "thinking"}

// Godot -> Python
{"status": "ok"}
{"status": "error", "message": "..."}
```

### Rationale

- **QThread for Agent Loop**: Keeps UI responsive while agent runs
- **Placeholder sleeps**: Allow testing loop structure before real implementation
- **IPC stub**: Enable avatar integration without blocking core development

