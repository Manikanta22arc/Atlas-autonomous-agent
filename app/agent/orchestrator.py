import re
from pathlib import Path
from app.agent.loop import BrowserAgentLoop
from app.agent.memory import SessionMemory
from app.config import settings
from app.guardrails.safety import requires_approval
from app.llm.client import ResilientGeminiClient
from app.os_control.app_launcher import launch_application
from app.os_control.desktop_actions import adjust_volume, take_screenshot
from app.os_control.system_monitor import get_system_status
from app.services.execution_logger import log_execution
from app.tools.filesystem_tools import list_workspace_files, read_workspace_file, write_workspace_file


class AtlasOrchestrator:
    def __init__(self) -> None:
        self.llm = ResilientGeminiClient()
        self.memory = SessionMemory(max_turns=8)
        self.browser_loop = BrowserAgentLoop(self.llm)

    def _count_screenshots(self) -> str:
        dirs = [settings.screenshots_dir, settings.workspace_dir, Path.home() / "Pictures" / "Screenshots"]
        found = []
        for d in dirs:
            if d.exists():
                found.extend([p for p in d.glob("*.png") if p.is_file()])
        unique = sorted({p.resolve() for p in found})
        if not unique:
            return "0 screenshots found in screenshots/, workspace/, or Pictures/Screenshots."
        names = ", ".join(p.name for p in unique[:10])
        return f"Found {len(unique)} screenshot(s): {names}"

    def _fast_local_route(self, cmd: str) -> str | None:
        cleaned = cmd.strip().lower().strip(" .,!?")

        # 1. Conversational fast-paths
        if cleaned in {"thank you", "thanks", "thanks atlas", "thank you atlas"}:
            return "You're welcome."
        if cleaned in {"hi", "hello", "hey", "good morning", "good evening"}:
            return "Online and ready. What do you need?"
        if cleaned in {"never mind", "cancel", "nothing", "skip"}:
            return "Standing by."

        # 2. System diagnostics
        if any(k in cleaned for k in ["system status", "cpu", "ram", "memory usage", "battery", "diagnostics"]):
            return get_system_status()

        # 3. Screenshot capture vs. screenshot count/list
        if "screenshot" in cleaned and any(w in cleaned for w in ["how many", "count", "list", "check", "find", "show"]):
            return self._count_screenshots()
        if cleaned in {"screenshot", "take screenshot", "take a screenshot", "capture screen", "capture desktop"}:
            return take_screenshot()

        # 4. Volume controls
        if "volume" in cleaned or "mute" in cleaned:
            return adjust_volume(cleaned)

        # 5. Workspace listing
        if cleaned in {"list workspace", "show workspace", "workspace files", "list files"}:
            return list_workspace_files()

        # 6. Direct app or URL opening ("open microsoft edge", "open notepad", "launch chrome", etc.)
        open_match = re.match(r"^(?:open|launch|start)\s+(.+)$", cleaned)
        if open_match:
            target = open_match.group(1).strip()
            # Route multi-step web tasks ("open youtube and search...") to browser agent instead
            if " and " not in target and " search " not in target:
                return launch_application(target)

        return None

    def handle_command(self, command: str, source: str = "api") -> str:
        import time
        t0 = time.perf_counter()
        raw = command.strip()
        if not raw:
            return "Empty command."

        try:
            # Fast local execution (<50ms, zero API calls)
            local_reply = self._fast_local_route(raw)
            if local_reply is not None:
                elapsed = round(time.perf_counter() - t0, 3)
                self.memory.add_turn(raw, local_reply)
                log_execution(source=source, command=raw, reply=local_reply, status="success", elapsed=elapsed)
                return local_reply

            # Browser / web automation routing
            web_triggers = ("http://", "https://", "www.", "browse ", "go to ", "navigate ", "scrape ", "hacker news", "youtube", "google ")
            if any(t in raw.lower() for t in web_triggers):
                reply = self.browser_loop.run(raw)
                elapsed = round(time.perf_counter() - t0, 3)
                self.memory.add_turn(raw, reply)
                log_execution(source=source, command=raw, reply=reply, status="success", elapsed=elapsed)
                return reply

            # General LLM reasoning fallback
            context = self.memory.format_context()
            prompt = f"{context}\nUser command: {raw}" if context else raw
            resp = self.llm.generate(prompt, "You are Atlas, a concise desktop AI assistant. Keep replies under 3 sentences.")
            reply = (resp.text or "Done.").strip()
            elapsed = round(time.perf_counter() - t0, 3)
            self.memory.add_turn(raw, reply)
            log_execution(source=source, command=raw, reply=reply, status="success", elapsed=elapsed)
            return reply

        except Exception as exc:
            elapsed = round(time.perf_counter() - t0, 3)
            err = f"Execution error: {exc}"
            log_execution(source=source, command=raw, reply=err, status="error", elapsed=elapsed)
            return err
