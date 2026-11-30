import time
from google.genai import types
from app.agent.loop import execute_web_task
from app.agent.memory import SessionMemory
from app.llm.client import ResilientGeminiClient
from app.os_control import app_launcher, desktop_actions, system_monitor
from app.services.execution_logger import log_execution
from app.tools.filesystem_tools import list_workspace_files, read_workspace_file

ATLAS_PERSONA = """
You are Atlas, a sharp, loyal Windows desktop and autonomous AI assistant.
Reply concisely (1 to 2 sentences max).
Use OS tools for desktop commands, workspace tools for local files, or `run_autonomous_web_task` for web browsing, scraping, and multi-step research.
""".strip()

OS_TOOL_DECLARATIONS = [
    {
        "name": "open_application",
        "description": "Opens a Windows application (Chrome, VS Code, Notepad, Calculator, PowerShell, Terminal, File Explorer, Spotify, Task Manager).",
        "parameters": {
            "type": "object",
            "properties": {"app_name": {"type": "string"}},
            "required": ["app_name"],
        },
    },
    {
        "name": "open_url",
        "description": "Opens a specific website URL in the browser.",
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "get_system_diagnostics",
        "description": "Checks laptop CPU, RAM, disk, and battery metrics.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "adjust_volume",
        "description": "Increases, decreases, or mutes Windows system volume.",
        "parameters": {
            "type": "object",
            "properties": {"action": {"type": "string", "enum": ["up", "down", "mute"]}},
            "required": ["action"],
        },
    },
    {
        "name": "capture_desktop_screenshot",
        "description": "Captures a full screenshot of the Windows desktop.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "play_youtube",
        "description": "Plays a song or video on YouTube.",
        "parameters": {
            "type": "object",
            "properties": {"topic": {"type": "string"}},
            "required": ["topic"],
        },
    },
    {
        "name": "search_google",
        "description": "Searches Google for a query in the browser.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "list_workspace_files",
        "description": "Lists all files saved inside the sandboxed workspace directory.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "read_workspace_file",
        "description": "Reads the contents of a text, Markdown, or PDF file inside workspace/.",
        "parameters": {
            "type": "object",
            "properties": {"filename": {"type": "string"}},
            "required": ["filename"],
        },
    },
    {
        "name": "run_autonomous_web_task",
        "description": "Uses a visual Playwright browser and workspace files to perform multi-step web research, extract data, fill forms, or save reports.",
        "parameters": {
            "type": "object",
            "properties": {"goal": {"type": "string"}},
            "required": ["goal"],
        },
    },
]


class AtlasOrchestrator:
    def __init__(self) -> None:
        self.llm = ResilientGeminiClient()
        self.memory = SessionMemory(max_turns=8)

    def _fast_local_route(self, cmd: str) -> str | None:
        cleaned = cmd.strip(" .,!?")
        if cleaned in {"thank you", "thanks", "thanks atlas", "thank you atlas"}:
            return "You're welcome."
        if cleaned in {"hi", "hello", "hey", "good morning", "good evening"}:
            return "Online and ready. What do you need?"
        if cleaned in {"never mind", "cancel", "nothing", "skip"}:
            return "Standing by."
        if cmd.startswith("open "):
            target = cmd.replace("open ", "", 1).strip()
            if target in app_launcher.APP_COMMANDS:
                return app_launcher.open_application(target)
        if any(w in cmd for w in ("system status", "battery", "cpu", "ram")):
            return system_monitor.get_system_diagnostics()
        if "volume up" in cmd or "increase volume" in cmd:
            return desktop_actions.adjust_volume("up")
        if "volume down" in cmd or "decrease volume" in cmd:
            return desktop_actions.adjust_volume("down")
        if "mute" in cmd:
            return desktop_actions.adjust_volume("mute")
        if "screenshot" in cmd:
            return desktop_actions.capture_desktop_screenshot()
        if cmd in {"list files", "list workspace", "workspace files"}:
            return list_workspace_files()
        if cmd.startswith("play ") and "youtube" in cmd:
            topic = cmd.replace("play ", "", 1).replace("on youtube", "").strip()
            return desktop_actions.play_youtube(topic)
        return None

    def _dispatch_tool(self, name: str, args: dict, source: str = "cli") -> str:
        if name == "open_application":
            return app_launcher.open_application(args["app_name"])
        if name == "open_url":
            return app_launcher.open_url(args["url"])
        if name == "get_system_diagnostics":
            return system_monitor.get_system_diagnostics()
        if name == "adjust_volume":
            return desktop_actions.adjust_volume(args["action"])
        if name == "capture_desktop_screenshot":
            return desktop_actions.capture_desktop_screenshot()
        if name == "play_youtube":
            return desktop_actions.play_youtube(args["topic"])
        if name == "search_google":
            return desktop_actions.search_google(args["query"])
        if name == "list_workspace_files":
            return list_workspace_files()
        if name == "read_workspace_file":
            return read_workspace_file(args["filename"])
        if name == "run_autonomous_web_task":
            mode = "voice" if source == "voice" else "cli"
            return execute_web_task(args["goal"], mode=mode)
        return f"Unknown tool: {name}"

    def handle_command(self, user_command: str, source: str = "cli") -> str:
        t0 = time.perf_counter()
        try:
            fast_reply = self._fast_local_route(user_command.lower().strip())
            if fast_reply:
                elapsed = time.perf_counter() - t0
                self.memory.add_turn(user_command, fast_reply)
                log_execution(user_command, fast_reply, elapsed, "success", source)
                return fast_reply

            context = self.memory.format_context()
            full_prompt = f"{context}\n\nCURRENT COMMAND: {user_command}" if context else user_command

            tools = [types.Tool(function_declarations=OS_TOOL_DECLARATIONS)]
            response = self.llm.generate(
                contents=full_prompt,
                system_instruction=ATLAS_PERSONA,
                tools=tools,
                temperature=0.2,
            )

            if response.function_calls:
                call = response.function_calls[0]
                args = dict(call.args) if call.args else {}
                reply = self._dispatch_tool(call.name, args, source=source)
            else:
                reply = response.text.strip() if response.text else "Done."

            elapsed = time.perf_counter() - t0
            self.memory.add_turn(user_command, reply)
            log_execution(user_command, reply, elapsed, "success", source)
            return reply
        except Exception as exc:
            elapsed = time.perf_counter() - t0
            log_execution(user_command, str(exc), elapsed, "error", source)
            raise

