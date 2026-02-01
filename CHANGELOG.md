# Changelog

All notable changes to the PyXA project will be documented in this file.

## [0.7.0] - 2026-02-01 (The Firewall)
### Added
- **Security Scanner** (`src/pyxa/security/scanner.py`): AST-based static analysis.
    - Detects dangerous imports (os, subprocess) -> Blocks.
    - Detects network imports (requests, socket) -> Requires Approval.
- **Permission System** (`src/pyxa/security/permissions.py`): Human-in-the-loop.
    - Persists to `data/permissions.json`.
    - API: `/control/approve`, `/control/pending`.
- **Windows Sandbox** (`src/pyxa/core/sandbox.py`): Code Interpreter isolation.
    - Generates `.wsb` config dynamically.
    - Skill: `secure_code_execution`.

## [0.6.0] - 2026-02-01 (Interface Mastery)
### Added
- **Mission Control UI**: `ui/dashboard` (Tauri/React).
    - Stop/Start Toggle (Instant Pause).
    - Avatar Visibility Toggle (ZeroMQ).
    - Metrics Card (Real-time Token Usage).
- **Backend API**: `src/pyxa/server/api.py`.
    - `/control/pause`, `/control/resume`, `/control/avatar`.
    - `/stats` for monitoring.
- **OpenClaw Protocol**: `src/pyxa/skills/openclaw.py`.
    - Extensible plugin system for `skills/community/`.
    - Dynamic loading with error isolation.

## [0.5.0] - 2026-02-01 (Production Ready)
### Added
- **Secrets Manager**: `src/pyxa/core/secrets.py` with Fernet encryption.
    - Zero-Trust architecture: Keys are encrypted on disk (`data/secrets.enc`).
    - `data/master.key` generated on first run.
- **Watchdog**: `src/pyxa/core/watchdog.py` for self-healing.
    - Monitors Backend API and Godot Avatar process.
    - Auto-restarts components on failure.
- **Build Pipeline**: `scripts/build_release.py` automation.
    - Bundles Backend (PyInstaller) and Frontend (Vite).
    - Handles hidden imports (`fastapi`, `winrt`, `cryptography`).

## [0.4.0] - 2026-01-31 (Hybrid Intelligence)
### Added
- **FastAPI Backend**: `src/pyxa/server/api.py` (Headless Brain) with `/status`, `/command`.
- **Tauri Frontend**: `ui/dashboard` (Mission Control) with Celestial Glassmorphism theme.
- **Daemon Skills**: `app_workflows.py` for YouTube PWA injection and WhatsApp Vision Flow.
- **Orchestration**: `run_all.py` to launch Server, UI, and Avatar simultaneously.

## [0.3.1] - 2026-01-31 (Daemon Skills)
### Added
- **PWA Scanner**: `src/pyxa/utils/pwa_scanner.py` for Zero-Click launching (Chrome/Edge/Brave).
- **Zero-Click YouTube**: `watch_youtube` now uses `yt_dlp` + PWA injection (no browser tabs).
- **Vision Flow WhatsApp**: `send_whatsapp` implements strict Visual Search -> Click -> Type flow.
- **Testing**: `tests/test_daemon.py` with full mocks.

## [0.4.0] - 2026-01-31 (Hybrid Intelligence)
### Added
- **BrainRouter**: `src/pyxa/brain/router.py` implementing adaptive routing.
    - **Adaptive Mode**: Tries Local first; falls back to Cloud on failure.
    - **Validation**: Checks for valid JSON and existing actions.
- **Routing Logic**: Updated `agent_loop.py` to use `BrainRouter` (Zero-Trust).
- **Testing**: `tests/test_hybrid_brain.py` for routing logic verification.

### Changed
- **Architecture**: `HybridBrain` replaced by `BrainRouter` (circular dependency fix).

### [0.3.0] - Phase 16: The Network
- **ClawHub Protocol**: Secure skill package manager with YAML frontmatter parsing and permission validation.
- **Moltbook Protocol**: Social layer event bus (opt-in) for agent achievements.
- **Skill Store UI**: New dashboard tab with grid layout, search, and install flow.
- **Tauri Integration**: Initialized Rust backend for native desktop capability (requires Visual Studio Build Tools).
- **Core**: Added `NetworkConfig` and `SkillLoader` support for frontmatter.

### Phase 15: The Librarian (Desktop RAG)
- **Knowledge Store**: Local Vector DB (LanceDB) with `fastembed` (ONNX) for zero-cloud embeddings.
- **Librarian**: Background `watchdog` process to auto-ingest PDF/DOCX/Text files from monitored folders.
- **RAG Injection**: Dynamic injection of relevant file chunks into the System Prompt for "Recall" capabilities.
- **Privacy**: Custom cache configuration to avoid Windows admin privileges and ensure local-only execution.

### Phase 14: The Firewall & UI Polish
- **Security**: Added `SecurityScanner` for AST-based risk analysis of community skills.
- **Permissions**: Implemented `PermissionManager` and `ApprovalModal` for human-in-the-loop control.
- **Sandbox**: Integrated Windows Sandbox (`.wsb`) for high-risk code execution.
- **UI**: Complete modernization of "Mission Control" dashboard (Celestial Glassmorphism, Mesh Gradients, Pure CSS).
- **Fix**: Resolved `threading` import error in `AgentLoop`.
- **Dependencies**: Added `fastapi`, `uvicorn`, `yt-dlp`.

### Changed
- **Dependency**: Added `pywin32` for Shortcut analysis.

### Changed
- **Architecture**: Split Monolith (PyQt) into Distributed System (FastAPI + React).
- **Agent Loop**: Exposed `get_state()` and `submit_input()` for API access.
- **Dependencies**: Added `fastapi`, `uvicorn`, `yt-dlp`.

### Fixed
- **Daemon Logic**: Renamed module to `app_workflows.py` for clarity.

## [0.2.5] - Phase 13: Hybrid Brain & Cloud Integration

### Added
- **Hybrid Brain Architecture**:
    - `src/pyxa/core/config.py`: Centralized configuration with `BrainConfig`, `UIConfig`, `ConfigManager`.
    - `src/pyxa/brain/llm.py`: Complete rewrite with `LocalBrain`, `CloudBrain`, `HybridBrain` classes.
    - Automatic fallback between Cloud and Local providers.
    - Token tracking for cost awareness.
    - Retry logic with exponential backoff.

- **Cloud Provider Support**:
    - DeepSeek, OpenAI, Gemini, Groq presets.
    - OpenAI-compatible API for easy provider switching.
    - Persistent settings in `data/brain_config.json`.

- **UI Enhancements**:
    - `SettingsDialog` for configuring API keys and providers.
    - Provider badge (☁️ Cloud / 💻 Local) in header.
    - Quick Actions bar: Stop/Start toggle, Toggle Avatar.
    - Token counter display.

- **Godot Integration**:
    - `send_command()` method in `godot_bridge.py`.
    - Avatar visibility commands (`show_avatar`/`hide_avatar`).
    - `_handle_command()` in `ZMQSubscriber.gd`.

### Changed
- `prompts.py`: Added explicit "Open URL" shortcuts for better command routing.

## [0.2.0] - Phase 6: Memory & Mastery

### Added
- **Memory System**:
    - `src/pyxa/memory/vector_store.py`: Local Vector DB using LanceDB.
    - `AgentLoop` now retrieves relevant past interactions ("Memory Context") in `_orient`.
    - `AgentLoop` now saves successful interactions to memory in `_verify`.

- **Automation Layer**:
    - `src/pyxa/skills/windows_control.py`: Accessibility Tree-based UI automation (find, click, type, read).
    - `src/pyxa/skills/launcher.py`: AUMID-based App Launcher with PWA priority.
    - `src/pyxa/skills/filesystem.py`: Safe file operations (list, read, write).
    - `src/pyxa/skills/web.py`: Web browsing and DuckDuckGo search.

- **Skill Registry**:
    - Dynamic tool registration via `@register_skill` decorator.
    - Integration into `src/pyxa/brain/prompts.py` to auto-generate System Prompt tool definitions.

### Changed
- **Agent Core**:
    - `AgentLoop` heavily refactored to support Dynamic Tool Execution in `_act`.
    - `USER_PROMPT_TEMPLATE` updated to include Memory Context.
    - `_verify` now supports conditional memory logging.

### Fixed
- **Startup Stability**:
    - Fixed infinite recursion loop caused by `multiprocessing` spawn on import (Lazy loaded Voice Stack).
    - Fixed `AttributesError` in Agent Loop due to incorrect UI Element access (Object vs Dict).
    - Fixed `COMException (0x80263001)` on systems with DWM Composition disabled (Added safety check before Mica).
    - Fixed `mkl_malloc` memory errors by setting `KMP_DUPLICATE_LIB_OK=TRUE` and single-thread OMP mode.
- Fixed import errors in `pyxa.ipc` package.

## [0.1.0] - Phase 1-5: Foundation
- Initial OODA-V Loop implementation.
- Godot Avatar sidecar integration.
- Vision System (winsdk/Windows.Media.Ocr).
- Voice Stack (Hearing System).
