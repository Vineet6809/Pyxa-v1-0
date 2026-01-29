# PyXA Architecture Decisions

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
| Vision (Fast) | winsdk (Windows.Media.Ocr) | Zero RAM overhead, <200ms latency |
| Vision (Deep) | DeepSeek-OCR2 | On-demand loading for document analysis |
| Avatar | Godot 4 Sidecar | Per-pixel transparency, mouse passthrough |
| IPC | ZeroMQ (TCP 127.0.0.1:5555) | Low-latency Python↔Godot messaging |
| Audio | pyaudiowpatch | WASAPI Loopback for system audio capture |

### Design Principles

1. **Truth-First**: Every action is verified by visual feedback
2. **Zero-Sum Memory**: Total RAM budget ~8GB for all AI components
3. **Calm UI**: "Celestial Glassmorphism" theme (#2c435d) - minimal, always-there

### Directory Structure

```
Pyxa-v1/
├── src/pyxa/           # Main Python package
│   ├── core/           # Execution controller, state machine
│   ├── ui/             # PyQt6 components, QSS styles
│   ├── vision/         # OCR wrappers (Windows.Media.Ocr)
│   ├── ipc/            # ZeroMQ bridge to Godot
│   └── voice/          # TTS/STT (Kokoro, Faster-Whisper)
├── godot/              # Avatar sidecar project
├── docs/               # Architecture documentation
└── sandbox/            # Windows Sandbox configurations
```
