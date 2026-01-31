# PyXA: Python Extensible Agent (v1.0)
> *A Zero-Trust, Local-First Digital Operator for Windows 11*

![PyXA Banner](https://via.placeholder.com/800x200.png?text=PyXA+Digital+Operator)

PyXA is an autonomous AI agent designed to operate your Windows PC. It combines a local "Brain" (LLM) with a "Body" (Vision, Voice, Avatar) to understand your intent and execute tasks securely.

## 🚀 Features
-   **Zero-Trust Architecture**: Every action is a hypothesis that must be verified.
-   **Local-First**: Runs on-device using quantized models (Llama/Mistral/Qwen).
-   **Holographic Avatar**: Custom Godot-based sidecar interface.
-   **Deep Integration**: Winsdk, PyAudiowPatch, and UIAutomation for native control.

## 🛠️ Installation

### Prerequisites
-   Windows 11 (Strict Requirement)
-   Python 3.10+
-   Visual C++ Redistributables (for OnnxRuntime/Llama.cpp)

### Setup
1.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/pyxa.git
    cd pyxa
    ```

2.  **Install Dependencies**:
    ```bash
    pip install poetry
    poetry install
    # OR
    pip install -r requirements.txt (if generated)
    ```

3.  **Setup Godot (Optional)**:
    -   Download Godot 4.x.
    -   Open `godot/project.godot`.
    -   Export project as `Avatar.exe` to the root folder (optional for `run_all.py`).

## 🎮 Usage

### Launching PyXA
Run the orchestrator to start the Agent and Avatar:
```bash
python run_all.py
```

### Voice Commands
PyXA is always listening (no wake word required). Just speak or type your command.
*   *"Hey PyXA, organize my downloads folder."*
*   *"Computer, open Notepad and type a poem."*
*   *"What is on my screen?"*

### Keyboard Shortcuts
-   **CTRL+ALT+Q**: Emergency Kill Switch (Immediately terminates agent loop).

## 🏗️ Architecture
-   **Brain**: `llama-cpp-python` / `TaskPlanner`
-   **Eyes**: `Windows.Media.Ocr` (WinRT)
-   **Ears**: `RealtimeSTT` / `pyaudiowpatch` (System Loopback)
-   **Voice**: `Kokoro-ONNX`
-   **Hands**: `pyautogui` / `uiautomation`

## 📜 Credits
-   **Architect**: [Your Name/User]
-   **Engineered by**: Google DeepMind / Gemini Prototype
-   **Avatar Tech**: Godot Engine 4
-   **Speech Tech**: RealtimeSTT, Kokoro

---
*Built with ❤️ for the Local AI Community.*
