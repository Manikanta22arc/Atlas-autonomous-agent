from playwright.async_api import Page

SOM_INJECT_JS = """
() => {
    document.querySelectorAll('.atlas-som-badge').forEach(el => el.remove());
    const selectors = 'a, button, input, textarea, select, [role="button"], [onclick]';
    const elements = Array.from(document.querySelectorAll(selectors));
    const catalog = [];
    let idCounter = 1;

    for (const el of elements) {
        const rect = el.getBoundingClientRect();
        const style = window.getComputedStyle(el);
        if (
            rect.width < 5 || rect.height < 5 ||
            style.visibility === 'hidden' || style.display === 'none' ||
            rect.bottom < 0 || rect.top > window.innerHeight
        ) {
            continue;
        }

        const somId = idCounter++;
        el.setAttribute('data-atlas-id', String(somId));

        const badge = document.createElement('div');
        badge.className = 'atlas-som-badge';
        badge.textContent = String(somId);
        Object.assign(badge.style, {
            position: 'fixed',
            left: `${Math.max(0, rect.left)}px`,
            top: `${Math.max(0, rect.top)}px`,
            background: '#ff2e2e',
            color: '#ffffff',
            fontSize: '11px',
            fontWeight: 'bold',
            padding: '1px 4px',
            borderRadius: '3px',
            zIndex: '2147483647',
            pointerEvents: 'none',
            boxShadow: '0 1px 2px rgba(0,0,0,0.6)'
        });
        document.body.appendChild(badge);

        const label = (
            el.innerText ||
            el.getAttribute('aria-label') ||
            el.getAttribute('placeholder') ||
            el.getAttribute('name') ||
            el.value ||
            ''
        ).trim().replace(/\\s+/g, ' ').slice(0, 80);

        catalog.push({
            id: somId,
            tag: el.tagName.toLowerCase(),
            type: el.getAttribute('type') || '',
            label: label
        });
    }
    return catalog;
}
"""

SOM_CLEANUP_JS = """
() => {
    document.querySelectorAll('.atlas-som-badge').forEach(el => el.remove());
}
"""


async def tag_interactive_elements(page: Page) -> list[dict]:
    """Injects numbered visual badges onto visible interactive elements."""
    return await page.evaluate(SOM_INJECT_JS)


async def clear_badges(page: Page) -> None:
    """Removes injected Set-of-Mark overlays from the DOM."""
    await page.evaluate(SOM_CLEANUP_JS)