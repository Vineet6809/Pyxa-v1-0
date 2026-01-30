# PyXA Architecture Decisions

## Overview

This document records architectural decisions for PyXA, a **Zero-Trust Digital Operator** optimized for the Intel i5-1235U platform. PyXA follows the philosophy that **the system trusts nothing, especially the LLM**.

---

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
| Vision (Fast) | PyWinRT (Windows.Media.Ocr) | Zero RAM overhead, <200ms latency |
| Vision (Deep) | DeepSeek-OCR2 | On-demand loading for document analysis |
| Avatar | Godot 4 Sidecar | Per-pixel transparency, mouse passthrough |
| IPC | ZeroMQ (TCP 127.0.0.1:5555) | Low-latency Python↔Godot messaging |
| Audio | pyaudiowpatch | WASAPI Loopback for system audio capture |

### Design Principles

1. **Truth-First**: Every action is verified by visual feedback
2. **Zero-Sum Memory**: Total RAM budget ~8GB for all AI components
3. **Calm UI**: "Celestial Glassmorphism" theme (#2c435d) - minimal, always-there

---

## 2026-01-29: OODA-V Control Loop

### Decision: Zero-Trust OODA-V Architecture

PyXA extends the classic military OODA loop with a critical **Verify** phase:

```
┌──────────────────────────────────────────────────────┐
│                    OODA-V LOOP                       │
├──────────────────────────────────────────────────────┤
│                                                      │
│   ┌─────────┐    ┌─────────┐    ┌─────────┐         │
│   │ OBSERVE │───▶│ ORIENT  │───▶│ DECIDE  │         │
│   └─────────┘    └─────────┘    └─────────┘         │
│        ▲                              │              │
│        │                              ▼              │
│   ┌─────────┐    ┌─────────┐    ┌─────────┐         │
│   │  SELF-  │◀───│ VERIFY  │◀───│   ACT   │         │
│   │ CORRECT │    └─────────┘    └─────────┘         │
│   └────┬────┘         │                              │
│        │              │ Success                      │
│        │              ▼                              │
│        └────────▶ Continue                           │
│                                                      │
└──────────────────────────────────────────────────────┘
```

#### Phase Responsibilities

| Phase | Responsibility | Implementation |
|-------|----------------|----------------|
| **OBSERVE** | Capture screen via mss + OCR | `vision/` module, pHash |
| **ORIENT** | Build semantic context, PII redaction | Presidio, context builder |
| **DECIDE** | Query LLM for atomic action | Qwen-3 3B via llama.cpp |
| **ACT** | Execute mouse/keyboard primitive | `pyautogui` or `ctypes` |
| **VERIFY** | Confirm expected effect occurred | pHash comparison |
| **SELF-CORRECT** | Diagnose failure, retry | LLM-assisted diagnosis |

> [!IMPORTANT]
> The **VERIFY** phase is the critical differentiator. Standard agents "fire and forget" actions. PyXA re-captures the screen after every action and confirms the expected change occurred. If not, it enters **Self-Correction Mode**.

### Self-Correction Mode

When verification fails, PyXA does NOT proceed blindly:

1. Take fresh screenshot
2. Query LLM: *"I clicked [X] but [Y] appeared. Diagnose."*
3. LLM identifies issue (e.g., popup blocking, slow load)
4. Generate corrective action
5. Retry (max 3 attempts before escalating to user)

---

## 2026-01-29: Three-Tier Safety Architecture

### Decision: Hardware-Level Kill Switch + Heuristic Safety

> [!CAUTION]
> Giving AI control over mouse and keyboard carries inherent risk. PyXA implements multiple layers of protection with the philosophy that **safety cannot be bypassed**.

### Tier 1: Global Kill Switch Flag

```python
# core/safety.py
KILL_SWITCH_ENGAGED: bool = False  # Global, thread-safe

# Checked at EVERY iteration of the OODA-V loop
while agent_running:
    if is_kill_switch_engaged():  # ← First thing checked
        HALT_IMMEDIATELY()
```

- **Type**: Global boolean with thread-safe access via mutex
- **Scope**: Can be set from ANY thread, ANY module
- **Effect**: Immediately halts agent loop on next iteration

### Tier 2: Hardware Hotkey (Ctrl+Alt+P)

```python
# Uses pynput for kernel-level keyboard hooks
from pynput import keyboard

hotkey_listener = keyboard.GlobalHotKeys({
    '<ctrl>+<alt>+p': engage_kill_switch
})
hotkey_listener.start()
```

- **Implementation**: `pynput` GlobalHotKeys (kernel-level)
- **Hotkey**: `Ctrl+Alt+P` (configurable)
- **Behavior**: Fires `engage_kill_switch()` instantly
- **Priority**: Works even if PyXA window is not focused

### Tier 3: Human Override Detection (Heuristic Safety)

```python
# core/safety.py - MouseVelocityMonitor
class MouseVelocityMonitor:
    VELOCITY_THRESHOLD = 2500  # pixels/second
    DIRECTION_CHANGES = 3      # rapid changes
```

**Concept**: When a human "fights" the cursor (high velocity + erratic direction changes), the agent should **voluntarily yield control**.

**Algorithm**:
1. Track last N mouse positions with timestamps
2. Calculate instantaneous velocity
3. Count direction reversals (>90° changes)
4. If velocity > threshold AND direction_changes ≥ 3 → YIELD

**Result**: Agent pauses and waits for user to stabilize, without requiring explicit kill switch activation.

### Safety State Machine

```
┌─────────────────────────────────────────────────┐
│            SAFETY STATE MACHINE                 │
├─────────────────────────────────────────────────┤
│                                                 │
│   ┌────────┐   trigger()   ┌───────────┐       │
│   │ ARMED  │──────────────▶│ TRIGGERED │       │
│   └────┬───┘               └───────────┘       │
│        │                         │              │
│        │ human override          │ restore()    │
│        ▼                         ▼              │
│   ┌─────────┐              ┌────────┐          │
│   │ YIELDED │              │ ARMED  │          │
│   └─────────┘              └────────┘          │
│                                                 │
└─────────────────────────────────────────────────┘
```

---

## 2026-01-29: ZeroMQ IPC Protocol

### Decision: PUB/SUB Pattern for Godot Avatar

The Godot avatar runs as a **separate process** (Sidecar architecture). Communication is **one-way** (Python → Godot).

### Architecture

```
┌──────────────────┐         ┌──────────────────┐
│   Python PyXA    │         │   Godot Avatar   │
│                  │  ZMQ    │                  │
│  ┌────────────┐  │  PUB    │  ┌────────────┐  │
│  │ GodotBridge│══╬════════▶╬══│   ZMQ SUB  │  │
│  └────────────┘  │  JSON   │  └────────────┘  │
│                  │         │                  │
└──────────────────┘         └──────────────────┘
```

### Protocol Details

| Property | Value |
|----------|-------|
| **Pattern** | PUB/SUB (Publisher/Subscriber) |
| **Transport** | TCP |
| **Endpoint** | `tcp://127.0.0.1:5555` |
| **Serialization** | JSON |
| **Direction** | One-way (Python → Godot) |

### Message Types

| Type | Purpose | Payload Example |
|------|---------|-----------------|
| `state_update` | Change avatar visual state | `{"state": "thinking"}` |
| `emotion` | Trigger emotional expression | `{"emotion": "confused", "intensity": 0.8}` |
| `animation` | Play specific animation | `{"animation": "wave", "loop": false}` |
| `audio_cue` | TTS sync signal | `{"cue": "start", "duration_ms": 1500}` |
| `shutdown` | Graceful exit request | `{"reason": "Python exiting"}` |

### Message Format

```json
{
  "type": "state_update",
  "payload": {
    "state": "thinking"
  },
  "timestamp": 1738123456.789,
  "sequence": 42
}
```

### Avatar State Mapping

| Agent Phase | Avatar State | Visual Feedback |
|-------------|--------------|-----------------|
| `idle` | IDLE | Gentle floating bob |
| `observing` | OBSERVING | Looking around, yellow eye glow |
| `deciding` | THINKING | Concentrated, blue spin effect |
| `acting` | ACTING | Purposeful movement |
| `halted` | ERROR | Concerned expression |

---

## 2026-01-29: Perception Layer (Vision Engine)

### Decision: Dual-Engine Architecture ("Two-Eyed" Approach)

To balance real-time responsiveness with deep understanding, PyXA uses two distinct vision backends orchestrated by a single `VisionEngine`.

#### 1. Reflex Vision (The Fast Eye)
*   **Backend**: `Windows.Media.Ocr` (via `winrt`)
*   **Latency**: <200ms
*   **Characteristics**:
    *   **Zero-Copy** (when fully optimized): Architecture designed to map numpy arrays directly to IBuffer.
    *   **Native**: Uses OS-provided OCR engine (offline, privacy-safe).
    *   **Use Case**: Real-time loop (Observe phase), checking for UI changes, reading simple text.
*   **Constraint**: Requires Windows 10/11 and language packs.

#### 2. Analytical Vision (The Deep Eye)
*   **Backend**: DeepSeek-OCR2 (via `gradio_client` to HF Spaces)
*   **Latency**: 2-5+ seconds
*   **Characteristics**:
    *   **High Intelligence**: Understands structure, markdown, formulas, and complex layouts.
    *   **Remote**: Uses Hugging Face Spaces (Zero-Cost approach).
    *   **Use Case**: Document summarization, complex reasoning when Reflex fails.
*   **Constraint**: Network dependency, slower.

### Vision Pipeline

```
┌──────────────┐      ┌──────────────┐
│  Screen      │─────▶│ VisionEngine │
│  Capture     │      └──────┬───────┘
└──────────────┘             │
                             ▼
                  ┌─────────────────────┐
                  │    Decision Logic   │
                  └──────────┬──────────┘
             (Default)       │        (On Demand)
            ┌────────────────┴────────────────┐
            ▼                                 ▼
    ┌───────────────┐                 ┌───────────────┐
    │ Reflex Vision │                 │ Analytical    │
    │ (WinRT OCR)   │                 │ Vision        │
    └───────────────┘                 │ (DeepSeek)    │
            │                         └───────────────┘
            ▼                                 ▼
    ┌─────────────────────────────────────────────────┐
    │                  VisionResult                   │
    └─────────────────────────────────────────────────┘
```

---

## 2026-01-29: Cognitive Layer (The Brain)

### Decision: Local LLM Engine

**Decision**: Use `llama-cpp-python` with `Qwen 2.5 3B Instruct` (GGUF).

**Reasoning**:
- **Offline Capability**: User requires a "Local Digital Operator".
- **Hardware Fit**: 3B model (Q4_K_M ~2GB) fits comfortably in 16GB RAM alongside OS + Godot + Chrome.
- **Engine**: `llama.cpp` bindings provide best-in-class CPU performance (possible OpenBLAS/Vulkan acceleration).

**Interface**:
- `LlmEngine` class wraps `llama_cpp.Llama`.
- Enforces JSON output for structural command generation.

---

## 2026-01-29: Action Layer (The Hands)

### Decision: Execution Engine with Safety Wrappers

**Decision**: Implement `src/pyxa/core/execution.py` using `pyautogui` (reliable cross-platform baseline) wrapped in strict safety checks.

**Reasoning**:
- **Safety**: Every atomic action (click, type, scroll) MUST check `safety.KILL_SWITCH_ENGAGED` before execution.
- **Library**: `pyautogui` is stable and sufficient for standard OS interaction. `ctypes` reserved for low-level (e.g. game input) if needed later.

**Interface**:
- `ExecutionEngine` class.
- Methods: `click(x, y)`, `type_text(text)`, `scroll(dy)`.

---

## 2026-01-29: OODA-V Loop Integration (The Full Pipeline)

### Decision: Vision → Brain → Hands with pHash Verification

**Decision**: Integrate all subsystems into a cohesive OODA-V loop with perceptual hash (pHash) based verification.

**Architecture**:
1. **OBSERVE**: `VisionEngine.capture_and_process()` → OCR + screen buffer.
2. **ORIENT**: Get active window (Win32 `GetForegroundWindow`) + format semantic context.
3. **DECIDE**: `LlmEngine.predict()` with "Digital Operator" persona → JSON action.
4. **ACT**: `ExecutionEngine.click/type_text/scroll()` based on JSON.
5. **VERIFY**: Re-capture screen, compute pHash difference.
   - `diff > 0` → Screen changed → Action succeeded.
   - `diff == 0` → Screen unchanged → Self-Correction triggered.

**Self-Correction Logic**:
- Re-observe, diagnose failure via LLM, generate corrective action.
- Max 3 retries before yielding to user.

**Rationale**:
- pHash is robust to minor rendering differences but sensitive to actual UI changes.
- `imagehash` library provides efficient Python implementation.

---

## Rationale Summary

### Why QThread for Agent Loop?

- PyQt6's event loop must remain responsive for UI updates
- Agent loop runs potentially blocking operations (LLM inference, OCR)
- QThread allows signals/slots for clean communication

### Why pynput for Kill Switch?

- Kernel-level hooks work even when app not focused
- Cross-platform compatible (Windows/Linux/Mac)
- GlobalHotKeys is non-blocking, runs in separate thread

### Why ZeroMQ over Sockets/Pipes?

- Built-in PUB/SUB pattern (no custom protocol needed)
- Non-blocking sends (fire-and-forget)
- Language-agnostic (GDScript bindings available)
- Battle-tested for IPC use cases

### Why One-Way Communication?

- Godot is "dumb renderer" - just displays what it's told
- Python maintains all state and logic
- Simplifies protocol, eliminates sync issues
- Godot can crash/restart without affecting core loop

---

## 2026-01-29: System Hearing (The Ears)

### Decision: WASAPI Loopback + Faster Whisper

**Decision**: Implement `src/pyxa/voice/ears.py` using `pyaudiowpatch` for system audio capture and `faster_whisper` for local transcription.

**Reasoning**:
- **Requirement**: "Hear" what the user hears (System Audio), not just microphone input.
- **Technology**: `pyaudiowpatch` is the only Python library that supports WASAPI Loopback (capturing output device) on Windows without complex compiled drivers.
- **Engine**: `faster_whisper` (CTranslate2 backend) provides 4x speedup over vanilla OpenAI Whisper, essential for running on a CPU-bound i5-1235U.

**Architecture**:
- **Capture**: Minimal non-blocking callback pushes raw PCM chunks to a `queue.Queue`.
- **Processing**: Dedicated thread consumes queue.
- **VAD**: Energy-based Voice Activity Detection filters out silence to save CPU cycles.
- **Inference**: Batched audio (>1s) sent to `WhisperModel.transcribe`.
- **Output**: Transcribed text emitted via callback/signal to the Brain.

---

## 2026-01-29: Phase 4 - Voice & Avatar Overhaul

### Decision: Upgrade to RealtimeSTT for Hearing
**Decision**: Replace manual `ears.py` logic with `RealtimeSTT` library wrapping `HearingSystem`.
**Reasoning**:
- **Reliability**: `RealtimeSTT` handles buffering, VAD (WebRTC), and Wake Words efficiently.
- **Constraints**: Configured with `compute_type='int8'` and `cpu_threads=2` for i5-1235U.
- **Wake Word**: "Jarvis" or "PyXA" triggers active listening.
- **Loopback**: `pyaudiowpatch` used to discover System Audio device for "System Ear".

### Decision: Hybrid Speech Output (The Mouth)
**Decision**: Use a Dual-Engine approach in `speech.py`.
1.  **System Engine** (`winsdk.windows.media.speechsynthesis`): Low latency, Neutral/Assistant tone.
2.  **Emotional Engine** (`kokoro-onnx`): High latency, Expressive tone.
**Middleware**: `ai4bharat-transliteration` converts Hinglish -> Hindi Script -> TTS, ensuring correct pronunciation.

### Decision: Procedural Avatar
**Decision**: Replace Physics-based Rig with Sine-Wave Procedural Animation.
**Reasoning**:
- **Performance**: Physics engine was overkill for simple "floating" effect.
- **Control**: Sine waves allow precise synchronization with audio amplitude (Lip Sync).

