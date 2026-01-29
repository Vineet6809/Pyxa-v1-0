# Changelog

All notable changes to PyXA will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project scaffold with PyQt6 + qfluentwidgets
- "Celestial Glassmorphism" theme (#2c435d) implementation
- Directory structure for core, ui, vision, ipc, and voice modules
- Placeholder modules for OCR (winsdk) and IPC (ZeroMQ) integration
- Architecture documentation in `docs/architecture_decisions.md`

### Technical Decisions
- Selected PyQt6 over Electron for memory efficiency (~50MB vs ~200MB)
- Adopted "Two-Eyed" vision strategy: Windows.Media.Ocr for reflex, DeepSeek-OCR2 for analysis
- ZeroMQ TCP bridge (127.0.0.1:5555) for Godot avatar communication
