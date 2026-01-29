# Changelog

All notable changes to PyXA will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-01-29 - Phase 1: Foundation

### Added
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
