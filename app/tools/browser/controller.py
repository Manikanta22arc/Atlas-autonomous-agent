from datetime import datetime
from playwright.async_api import Browser, BrowserContext, Page, async_playwright
from app.config import settings
from app.tools.browser.dom_reader import clear_badges, tag_interactive_elements


class BrowserController:
    def __init__(self, headless: bool = False) -> None:
        self.headless = headless
        self._pw = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self.page: Page | None = None
        self.last_elements: list[dict] = []


    async def _safe_evaluate(self, script: str, arg=None):
        for attempt in range(3):
            try:
                await self.page.wait_for_load_state("domcontentloaded", timeout=5000)
                return await self._safe_evaluate(script) if arg is None else await self._safe_evaluate(script, arg)
            except Exception as exc:
                if "Execution context was destroyed" in str(exc) and attempt < 2:
                    await self.page.wait_for_timeout(600)
                    continue
                raise

    async def start(self) -> None:
        if self.page:
            return
        self._pw = await async_playwright().start()
        for channel in ("chrome", "msedge", None):
            try:
                kwargs = {"headless": self.headless}
                if channel:
                    kwargs["channel"] = channel
                self._browser = await self._pw.chromium.launch(**kwargs)
                break
            except Exception:
                if channel is None:
                    raise
        self._context = await self._browser.new_context(viewport={"width": 1280, "height": 800})
        self.page = await self._context.new_page()

    async def navigate(self, url: str) -> str:
        await self.start()
        target = url if url.startswith(("http://", "https://")) else f"https://{url}"
        await self.page.goto(target, wait_until="domcontentloaded", timeout=20000)
        await self.page.wait_for_timeout(800)
        return f"Navigated to {self.page.url}"

    async def observe(self) -> tuple[str, list[dict]]:
        """Tags elements, captures an annotated screenshot, and cleans up badges."""
        await self.start()
        self.last_elements = await tag_interactive_elements(self.page)
        shot_path = settings.screenshots_dir / f"som_{datetime.now().strftime('%H%M%S_%f')}.png"
        await self.page.screenshot(path=str(shot_path))
        await clear_badges(self.page)
        return str(shot_path), self.last_elements

    async def click_id(self, element_id: int) -> str:
        locator = self.page.locator(f'[data-atlas-id="{element_id}"]').first
        await locator.click(timeout=8000)
        await self.page.wait_for_timeout(800)
        return f"Clicked element [{element_id}]."

    async def type_id(self, element_id: int, text: str, press_enter: bool = True) -> str:
        locator = self.page.locator(f'[data-atlas-id="{element_id}"]').first
        await locator.fill(text, timeout=8000)
        if press_enter:
            await locator.press("Enter")
            await self.page.wait_for_timeout(1000)
        return f"Typed '{text}' into element [{element_id}]."

    async def scroll_page(self, direction: str = "down") -> str:
        delta = 650 if direction == "down" else -650
        await self.page.mouse.wheel(0, delta)
        await self.page.wait_for_timeout(500)
        return f"Scrolled {direction}."

    async def extract_page_text(self) -> str:
        text = await self.page.inner_text("body")
        return " ".join(text.split())[:6000]

    async def close(self) -> None:
        if self._browser:
            await self._browser.close()
        if self._pw:
            await self._pw.stop()
        self.page = None
