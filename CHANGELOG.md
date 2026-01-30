# Changelog

All notable changes to the PyXA project will be documented in this file.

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
