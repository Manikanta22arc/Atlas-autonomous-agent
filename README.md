@'
# Atlas — Autonomous Desktop & Web AI Agent

Atlas is a hybrid voice- and API-driven autonomous assistant built with Python 3.11, FastAPI, Playwright, and the Google Gemini API. It pairs sub-50ms local Windows OS fast-paths with a multimodal Set-of-Mark (SoM) browser execution loop, a sandboxed workspace, dual-mode Human-in-the-Loop (HITL) safety guardrails, and a real-time web Command Center (`/ui`).

## Architecture & Core Capabilities

- **Sub-50ms Local OS Fast-Path:** Bypasses LLM round-trips for instant execution of Windows applications (`Chrome`, `VS Code`, `Notepad`, `Terminal`), system volume, desktop screenshots, YouTube/Google queries, conversational acknowledgments, and `psutil` hardware diagnostics (`CPU`, `RAM`, `disk`, `battery`).
- **Dual-Trigger Offline Voice Pipeline:** Combines local speech-to-text (`faster-whisper`) and Windows SAPI5 TTS (`pyttsx3`) triggered hands-free via wake word (`"Atlas"`) or on-demand via global Push-to-Talk hotkey (`Ctrl + Alt + Space`).
- **Multimodal Set-of-Mark (SoM) Web Agent:** Injects numbered `[ID]` badges onto interactive DOM elements in Playwright (`channel="chrome"`), feeding annotated screenshots and compact DOM catalogs into a ReAct loop for multi-step navigation, scraping, and form interaction.
- **Dual-Mode Human-in-the-Loop (HITL) Guardrails:** Intercepts high-risk actions (`Submit`, `Pay`, `Delete`, `Apply`) and dynamically requests spoken confirmation during voice runs or terminal/API confirmation during CLI/web runs.
- **Resilient Gemini Client:** Wraps `google-genai` (`gemini-3.8-flash`) with automatic exponential backoff and multi-model fallback chains (`gemini-3.5-flash`, `gemini-3.5-flash-lite`) to handle `429` rate limits and transient `503` errors.
- **Sandboxed Workspace & JSONL Audit Trail:** Enforces strict path-traversal protection inside `workspace/` and records every execution with latency, source, and status in `workspace/atlas_audit.jsonl`.
- **FastAPI Control Plane & Command Center UI (`/ui`):** Exposes synchronous (`/command`), background async (`/tasks/async`), and workspace management endpoints alongside an enterprise dark/light operator console featuring live ping telemetry, runtime model switching, emergency stop (`Esc`), filterable audit logs, an active task queue, and a resizable workspace file inspector.

## Project Structure

```text
atlas/
├── app/
│   ├── agent/          # Orchestrator, ReAct browser loop, rolling session memory
│   ├── guardrails/     # Dual-mode HITL risk classification & approval gates
│   ├── llm/            # ResilientGeminiClient with backoff & model fallbacks
│   ├── os_control/     # Windows app launcher, desktop controls, psutil diagnostics
│   ├── schemas/        # Pydantic v2 request & task status contracts
│   ├── services/       # Async background TaskManager & JSONL audit logger
│   ├── static/         # Atlas Command Center web UI (/ui)
│   ├── tools/          # Sandboxed workspace tools & SoM Playwright controller
│   ├── voice/          # Offline faster-whisper listener & pyttsx3 speaker
│   ├── config.py       # Environment configuration
│   └── main.py         # FastAPI control plane & UI routes
├── scripts/            # Silent Windows background startup scripts (.bat / .vbs)
├── tests/              # Offline pytest unit & integration suite
├── atlas_main.py       # Push-to-Talk (Ctrl+Alt+Space) + Wake-Word voice runner
├── cli_test.py         # Fast interactive text console
├── Dockerfile
└── docker-compose.yml
