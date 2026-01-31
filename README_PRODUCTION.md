# PyXA Production Guide 🚀

This guide explains how to use the production-ready build of PyXA.

## 📦 Distributed Bundle

The release build is located in `dist/PyXA_Release`. It contains:
1.  `PyXA.exe` (The Orchestrator)
2.  `src/pyxa/server/api` (Bundled Backend)
3.  `ui/dashboard/dist` (Bundled Frontend)
4.  `data/` (Configuration & Secrets)

## 🔐 Secrets Management (Zero-Trust)

PyXA no longer uses plain text keys in `config.py`. All sensitive API keys are encrypted.

### First Run
1.  Run `PyXA.exe`.
2.  It will automatically generate a **Master Key** at `data/master.key`.
    *   **WARNING**: Keep this file safe! If you lose it, you lose access to your encrypted secrets.
    *   **NEVER** commit this file to version control.

### Adding API Keys
To add your API keys (Groq, DeepSeek, OpenAI), usage manual injection or the upcoming UI features (Phase 13).

**Manual Injection (Python Console):**
```python
from src.pyxa.core.secrets import set_secret

# Open Python in the project root
set_secret("GROQ_API_KEY", "gsk_...")
set_secret("DEEPSEEK_API_KEY", "sk-...")
```

### File Locations
-   `data/master.key`: The symmetric encryption key (Fernet).
-   `data/secrets.enc`: The encrypted JSON store containing your API keys.

## 🐕 Self-Healing Watchdog

The built-in Watchdog service monitors the system health automatically.

-   **Checks**: Polls the Backend API and the Avatar Process every 5 seconds.
-   **Healing**: If a component hangs or crashes defined by a failure threshold, it is automatically restarted.
-   **Logs**: Check `logs/pyxa.log` for "Watchdog" entries to see health events.

## 🛠️ Re-Building

To create a fresh build:
```bash
python scripts/build_release.py
```
This will re-compile the Frontend and Backend, and refresh the `dist/PyXA_Release` folder.
