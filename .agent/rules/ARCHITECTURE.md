---
trigger: always_on
---

PyXA Project Constitution
1. Project Identity
Name: PyXA (Python Extensible Agent)

Type: Local-First Digital Operator

Target OS: Windows 11 (Strict Requirement)

Hardware: Intel Core i5-1235U (16GB RAM, Iris Xe). Constraint: Optimize for low VRAM usage.

2. The Model Roles (Delegation Doctrine)
We use a specific 65/35 split. You must adhere to the role active for the current prompt.

Role A: THE BUILDER (Gemini 3 Pro High)
Use for: UI Layouts, CSS/QSS styling, Godot Scene setup, Boilerplate, Documentation.

Behavior: Move fast. Generate complete files. Prioritize visual aesthetics ("Celestial Glassmorphism").

Constraint: Do not hallucinate WinRT APIs. If unsure about system internals, mark as "Requires Architect".

Role B: THE ARCHITECT (Claude Opus 4.5)
Use for: WinRT/Ctypes bridges, Memory Management, Windows Sandbox XML, Multiprocessing (IPC).

Behavior: Defensive coding. rigorous error handling. Zero-Copy performance optimization.

Constraint: Verify every ctypes structure against the Windows SDK documentation.

3. Technical Stack (Non-Negotiable)
GUI: PyQt6 with qfluentwidgets (Enable Mica effects).

Vision: winsdk (Windows.Media.Ocr). DO NOT USE: Tesseract, EasyOCR.

Avatar: Godot 4 Sidecar Process (communicates via ZeroMQ on localhost:5555).

Safety: Windows Sandbox (.wsb configuration). Code executed by PyXA must run here.

Audio: pyaudiowpatch (WASAPI Loopback) for hearing system audio.

4. Anti-Patterns (What to Avoid)
No Linux Commands: Do not suggest sudo, bash, or apt-get. Use PowerShell or winget.

No Heavy Weights: Do not suggest loading local LLMs > 3GB RAM.

No Electron: This is a Python/Qt project. Do not suggest web-based UI frameworks.
5. Documentation & Version Control (Mandatory)

You are responsible for maintaining the project history.

Docs First: Before writing code, update docs/architecture_decisions.md with the plan.

Git Maintenance: - After every major file creation or feature completion, run git add . and git commit -m "feat: <description>".

Maintain a CHANGELOG.md in the root.