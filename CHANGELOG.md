# Changelog

All notable changes to PyXA will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-01-30 - Phase 5: Skills & Avatar

### Added
- **Godot Project**: Materialized `godot/project.godot` and `godot/main.tscn` for transparent sidecar avatar.
- **Skill Registry**: `src/pyxa/skills/registry.py` with `@register_skill` decorator for exposing Python functions to LLM.
- **Tool Use Integration**: 
    - Dynamic `AVAILABLE_TOOLS` section in system prompt.
    - `call_tool` action type for invoking registered skills.
    - `chain` action type for sequencing multiple actions.
- **Updated Launcher**: `scripts/run_avatar.py` now auto-detects Godot executable.

### Changed
- **System Prompt**: Refactored to prioritize tool usage over primitive actions.
- **Agent Loop**: `_decide()` now fetches fresh system prompt with current tool definitions per cycle.
- **Execution Engine**: Added `execute()` dispatcher for unified action handling.

### Documentation
- Added `README_PHASE5.md` with Godot setup and Skill system usage guide.

---

## [0.1.0] - 2026-01-29 - Phase 1: Foundation
- **Core Architecture**: OODA-V (Observe, Orient, Decide, Act, Verify) Loop implemented in `core/agent_loop.py`.
- **Safety Layer**: Hardware-level kill switch stub and global safety flag in `core/safety.py`.
- **UI Shell**:
    - Frameless, transparent "Sidecar" window positioned on the right screen edge.
    - "Celestial Glassmorphism" theme (`#2c435d` @ 0.8 opacity).
    - Status Card widget showing agent state.
- **IPC Bridge**: ZeroMQ stub for Godot 4 avatar communication in `ipc/godot_bridge.py`.
- **Configuration**: Switched to `poetry` for dependency management in `pyproject.toml`.
- **Documentation**:
    - `rules.md`: Project Constitution.
    - `docs/architecture_decisions.md`: Comprehensive design docs.
    - `run.py`: Root entry point script.
- **Advanced Safety**:
    - `pynput` integration for kernel-level `Ctrl+Alt+P` kill switch.
    - `MouseVelocityMonitor` for Human Override detection (Heuristic Safety).
- **Core Logic**:
    - Full OODA-V implementation with **Self-Correction Loop**.
    - ZeroMQ PUB/SUB implementation for one-way avatar communication.

### Changed
- Replaced `qfluentwidgets` dependency with custom frameless implementation logic (though dependency remains in toml for future use provided by user).

### Technical Decisions
- **Threading**: Agent loop runs in a dedicated `QThread` to prevent UI freezing.
- **Zero-Trust**: Safety flag is checked at every iteration of the agent loop.

### Added - Perception Layer
- **DeepSeek Backend**: Integrated `gradio_client` for DeepSeek-OCR2 access (Zero-Cost Analytical Vision).
- **WinRT Backend**: Implemented local `Windows.Media.Ocr` support.
- **Vision Engine**: Orchestrator for switching between FAST (Local) and DEEP (Remote) vision modes.

### Changed
- **Migration**: Replaced `winsdk` with `winrt` (PyWinRT) packages to support Python 3.13.
- **Rules**: Amended Project Constitution to reflect PyWinRT usage.

### Fixed
- **PyWinRT Compatibility**: Updated `SoftwareBitmap` and `CryptographicBuffer` calls to match PyWinRT 3.x API (removed invalid parameters).
- **Stability**: Resolved `mss` thread-safety crashes and `agent_loop` circular imports.
- **Dependencies**: Added missing `winrt-Windows.Foundation.Collections`.
## Phase 4: The Soul (Voice & Avatar) - **COMPLETE**
- **Hearing**: `HearingSystem` with `RealtimeSTT` (Dual-Stream Mic/Loopback, "Jarvis" Wake Word).
- **Speech**: `VoiceEngine` (Hybrid WinRT/Kokoro).
    - **Voice Mixing**: ChatGPT-style Indian Accent (0.6 `af_bella` + 0.4 `hf_alpha`).
    - **Hinglish**: Middleware for Auto-Transliteration (Latin -> Devanagari).
- **Avatar**: `FloatingController.gd` (Godot 4) for Paimon-like physics-less motion.
- **IPC**: ZeroMQ Bridge (`godot_bridge.py` + `ZMQSubscriber.gd`) for state synchronization.
- **Core Integration**: `AgentLoop` updated to support `speak` actions and consume voice commands.
- **Utilities**: Added `scripts/run_avatar.py` for sidecar launching.

## Phase 3: Cognition (Local Brain)
