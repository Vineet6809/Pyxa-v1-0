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
## Phase 4: The Soul (Voice & Avatar)
- **Feat**: Implemented `HearingSystem` (RealtimeSTT + Wake Word "Jarvis").
- **Feat**: Implemented `VoiceEngine` (Hybrid TTS: System Fast / Kokoro Deep).
- **Feat**: Implemented `AvatarKinematics` (Godot script `FloatingController.gd`).
- **Core**: Integrated Voice Stack into `AgentLoop` (OODA-V).
- **Test**: Added `tests/test_voice_stack.py` for mocking hardware.

## Phase 3: Cognition (Local Brain)
- **Local Brain**: Integrated `llama-cpp-python` with `LlmEngine` (wraps Qwen 2.5 3B GGUF).
- **Action Primitives**: Implemented `ExecutionEngine` using `pyautogui` (click, type, scroll) wrapped in strict safety checks.
- **OODA-V Integration**:
    - Connected Vision → Brain → Hands.
    - Implemented **pHash Verification** (`imagehash`) to detect screen changes; triggers Self-Correction if diff is 0.
- **Persona**: Defined "Digital Operator" persona and strict JSON schema in `src/pyxa/brain/prompts.py`.

### Technical Decisions
- **Compilation**: Successfully compiled `llama-cpp-python` for Window 11 / Python 3.13 via custom `setup_vars.bat`.
- **Verification**: Used perceptual hashing to confirm action effects without relying on potentially hallucinated OCR text.

### Added - Voice Layer
- **System Hearing**: `EarEngine` (`src/pyxa/voice/ears.py`) using `pyaudiowpatch` (WASAPI Loopback) + `faster_whisper` (Int8).
- **Local TTS**: `Kokoro` (`kokoro-onnx`) implementation with fallback manual inference and workaround for library version bugs.
- **Audio Routing**:
    - **Ears**: Non-blocking queue-based capture with Energy VAD.
    - **Mouth**: Stereo-forced output via `sounddevice` to support Windows drivers.

### Added - Phase 4: Voice & Avatar Overhaul
- **Hearing**: Replaced manual implementation with `RealtimeSTT` (Hardware-Accelerated VAD + WebRTC).
    - Supports Microphone and System/Loopback Audio.
- **Speech**: Implemented `HybridSpeechEngine`.
    - **System Voice**: Low-latency `winrt.windows.media.speechsynthesis` (Neutral).
    - **Emotional Voice**: `Kokoro-82M` (ONNX) for expressive output.
    - **Hinglish Middleware**: `indic-transliteration` for Roman -> Devanagari conversion.
- **Avatar**: `procedural.py` Sine-Wave Animation Logic (Audio Reactive).

### Added - Phase 4 Refinement (PyXA 2.0)
- **Voice Mixing**: Implemented 60/40 British (`bf_emma`) + Hindi (`hf_alpha`) recipe for "Neerja-Clone" accent.
- **HinglishProcessor**: Added `src/pyxa/voice/tts.py` with `ai4bharat` CLI wrapper and `indic-transliteration` automatic fallback.
- **Hybrid Engine**: `VoiceEngine` class supporting FAST (WinRT) and DEEP (Kokoro Mixed) modes.
- **Hearing System**: Implemented `HearingSystem` wrapping `RealtimeSTT` with Wake Word detection ('Jarvis') and Loopback support.
