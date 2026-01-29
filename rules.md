# PyXA Project Rules

This file consolidates the project constitution for reference.

---

## 1. Project Identity

- **Name**: PyXA (Python Extensible Agent)
- **Type**: Local-First Digital Operator
- **Target OS**: Windows 11 (Strict Requirement)
- **Hardware**: Intel Core i5-1235U (16GB RAM, Iris Xe)
- **Constraint**: Optimize for low VRAM usage

---

## 2. The Model Roles (Delegation Doctrine)

We use a specific **65/35 split**. Adhere to the role active for the current prompt.

### 👷 Role A: THE BUILDER (Gemini 3 Pro High)
**Use for**: UI Layouts, CSS/QSS styling, Godot Scene setup, Boilerplate, Documentation.

**Behavior**: Move fast. Generate complete files. Prioritize visual aesthetics ("Celestial Glassmorphism").

**Constraint**: Do not hallucinate WinRT APIs. If unsure about system internals, mark as "Requires Architect".

### 🏛️ Role B: THE ARCHITECT (Claude Opus 4.5)
**Use for**: WinRT/Ctypes bridges, Memory Management, Windows Sandbox XML, Multiprocessing (IPC).

**Behavior**: Defensive coding. Rigorous error handling. Zero-Copy performance optimization.

**Constraint**: Verify every ctypes structure against the Windows SDK documentation.

---

## 3. Technical Stack (Non-Negotiable)

| Component | Technology | Notes |
|-----------|------------|-------|
| GUI | PyQt6 + qfluentwidgets | Enable Mica effects |
| Vision | winsdk (Windows.Media.Ocr) | **NO** Tesseract, EasyOCR |
| Avatar | Godot 4 Sidecar | ZeroMQ on localhost:5555 |
| Safety | Windows Sandbox | Code execution in .wsb containers |
| Audio | pyaudiowpatch | WASAPI Loopback |

---

## 4. Anti-Patterns (What to Avoid)

- ❌ **No Linux Commands**: Do not suggest `sudo`, `bash`, or `apt-get`. Use PowerShell or winget.
- ❌ **No Heavy Weights**: Do not suggest loading local LLMs > 3GB RAM.
- ❌ **No Electron**: This is a Python/Qt project. Do not suggest web-based UI frameworks.

---

## 5. Documentation & Version Control

- **Docs First**: Before writing code, update `docs/architecture_decisions.md` with the plan.
- **Git Maintenance**: After every major file creation, run `git add .` and `git commit -m "feat: <description>"`.
- **Maintain**: `CHANGELOG.md` in the root.

---

## 6. Theme: Celestial Glassmorphism

Primary color: `#2c435d` (deep celestial blue)

UI should be: **Calm, Minimal, Always-there**
