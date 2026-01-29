# PyXA - Python Extensible Agent

A **Local-First Digital Operator** for Windows 11.

PyXA is not a chatbot—it's an autonomous desktop agent that can see your screen, understand UI elements, and execute tasks while you work.

## ✨ Features

- **Celestial Glassmorphism UI** - Native Windows 11 Mica effects via PyQt6
- **Zero-Copy Vision** - Windows.Media.Ocr for instant screen reading
- **Avatar Companion** - Genshin-style 3D character via Godot 4 sidecar
- **Human-Safe** - All code execution happens in Windows Sandbox

## 🚀 Quick Start

```powershell
# Install with pip
pip install -e .

# Run PyXA
pyxa
```

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        PyXA Core                             │
├──────────────┬──────────────┬──────────────┬────────────────┤
│   UI Shell   │    Vision    │     IPC      │     Voice      │
│  (PyQt6)     │  (winrt)     │   (ZeroMQ)   │   (Kokoro)     │
└──────────────┴──────────────┴──────────────┴────────────────┘
                                     │
                                     ▼
                            ┌───────────────┐
                            │  Godot 4      │
                            │  Avatar       │
                            │  (Sidecar)    │
                            └───────────────┘
```

## 📋 Requirements

- Windows 11
- Python 3.11+
- Intel i5-1235U or better (16GB RAM recommended)

## 📚 Documentation

See [docs/architecture_decisions.md](docs/architecture_decisions.md) for technical details.
