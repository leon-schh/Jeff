import asyncio
import io
import logging

import discord
from jinja2 import Environment, PackageLoader
from playwright.async_api import async_playwright

log = logging.getLogger(__name__)

WIDTH = 800
TIMEOUT = 20
templates = Environment(loader=PackageLoader("jeff"), autoescape=True)
browser_slot = asyncio.Semaphore(1)


async def screenshot(html):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page(
                viewport={"width": WIDTH, "height": 100}, device_scale_factor=2, java_script_enabled=False
            )
            await page.set_content(html, wait_until="load")
            return await page.screenshot(full_page=True, type="jpeg", quality=90)
        finally:
            await browser.close()


async def render_card(template, description, **context):
    """Renvoie la carte en image, ou None si le rendu échoue."""
    try:
        html = templates.get_template(template).render(context)
        async with browser_slot:
            image = await asyncio.wait_for(screenshot(html), TIMEOUT)
    except Exception:
        log.exception("Échec du rendu de %s", template)
        return None
    return discord.File(io.BytesIO(image), filename="jeff.jpg", description=description[:1024])
