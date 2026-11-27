import asyncio
from pathlib import Path
from google.genai import types
from app.guardrails.safety import is_risky_action, request_approval
from app.llm.client import ResilientGeminiClient
from app.tools.browser.controller import BrowserController
from app.tools.filesystem_tools import write_workspace_file

REACT_SYSTEM_PROMPT = """
You are Atlas's autonomous browser and workspace execution agent.
You receive an annotated screenshot with red numeric [ID] badges on interactive elements, plus a compact DOM catalog.
Decide the single best next tool call to accomplish the user's goal.
When you have gathered the required information or completed the goal, call `finish_task` with a concise 1-2 sentence summary.
""".strip()

AGENT_TOOLS = [
    {
        "name": "navigate",
        "description": "Navigate the browser to a URL.",
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
    {
        "name": "click_element",
        "description": "Click an interactive element by its numeric Set-of-Mark [ID].",
        "parameters": {
            "type": "object",
            "properties": {"element_id": {"type": "integer"}},
            "required": ["element_id"],
        },
    },
    {
        "name": "type_text",
        "description": "Type text into an input field by its numeric [ID].",
        "parameters": {
            "type": "object",
            "properties": {
                "element_id": {"type": "integer"},
                "text": {"type": "string"},
                "press_enter": {"type": "boolean"},
            },
            "required": ["element_id", "text"],
        },
    },
    {
        "name": "scroll_page",
        "description": "Scroll the current web page up or down.",
        "parameters": {
            "type": "object",
            "properties": {"direction": {"type": "string", "enum": ["up", "down"]}},
            "required": ["direction"],
        },
    },
    {
        "name": "save_to_workspace",
        "description": "Save extracted notes, summaries, or reports into a file in workspace/.",
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["filename", "content"],
        },
    },
    {
        "name": "finish_task",
        "description": "Complete the autonomous task and return a concise 1-2 sentence summary.",
        "parameters": {
            "type": "object",
            "properties": {"summary": {"type": "string"}},
            "required": ["summary"],
        },
    },
]


class AutonomousWebAgent:
    def __init__(self, mode: str = "cli") -> None:
        self.llm = ResilientGeminiClient()
        self.mode = mode

    async def run(self, goal: str, max_steps: int = 8) -> str:
        browser = BrowserController(headless=False)
        tools = [types.Tool(function_declarations=AGENT_TOOLS)]
        history: list[str] = []

        try:
            await browser.navigate("https://www.google.com")

            for step in range(1, max_steps + 1):
                shot_path, elements = await browser.observe()
                page_text = await browser.extract_page_text()
                dom_summary = "\n".join(
                    f"[{el['id']}] <{el['tag']}> {el['label']}" for el in elements[:60]
                )

                prompt = (
                    f"GOAL: {goal}\n"
                    f"STEP: {step}/{max_steps}\n"
                    f"CURRENT URL: {browser.page.url}\n"
                    f"PREVIOUS STEPS: {history[-4:]}\n"
                    f"VISIBLE ELEMENTS:\n{dom_summary}\n"
                    f"PAGE TEXT SNIPPET:\n{page_text[:2000]}"
                )

                image_bytes = Path(shot_path).read_bytes()
                response = self.llm.generate(
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                        prompt,
                    ],
                    system_instruction=REACT_SYSTEM_PROMPT,
                    tools=tools,
                    temperature=0.2,
                )

                if not response.function_calls:
                    return response.text.strip() if response.text else "Task finished."

                fc = response.function_calls[0]
                args = dict(fc.args) if fc.args else {}
                print(f"Step {step}: {fc.name}({args})")

                if fc.name == "finish_task":
                    return args["summary"]
                elif fc.name == "navigate":
                    res = await browser.navigate(args["url"])
                elif fc.name == "click_element":
                    el_id = int(args["element_id"])
                    target_meta = next((e for e in elements if e["id"] == el_id), {})
                    desc = f"click {target_meta.get('label', f'element {el_id}')}"
                    if is_risky_action(desc) and not request_approval(desc, mode=self.mode):
                        return "Task stopped because confirmation was declined."
                    res = await browser.click_id(el_id)
                elif fc.name == "type_text":
                    res = await browser.type_id(
                        int(args["element_id"]),
                        args["text"],
                        args.get("press_enter", True),
                    )
                elif fc.name == "scroll_page":
                    res = await browser.scroll_page(args["direction"])
                elif fc.name == "save_to_workspace":
                    res = write_workspace_file(args["filename"], args["content"])
                else:
                    res = f"Unknown tool: {fc.name}"

                history.append(f"{fc.name} -> {res}")

            return "Reached step limit while working on the browser task."
        finally:
            await browser.close()


def execute_web_task(goal: str, mode: str = "cli") -> str:
    """Synchronous wrapper to run the async Playwright agent from CLI or voice."""
    agent = AutonomousWebAgent(mode=mode)
    return asyncio.run(agent.run(goal))
