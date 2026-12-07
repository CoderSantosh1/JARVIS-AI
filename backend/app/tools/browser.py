import asyncio
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import urlparse

from app.config import get_settings


class BrowserManager:
    """Manages an isolated Playwright Chromium session."""

    def __init__(self) -> None:
        self._playwright = None
        self._context = None
        self._page = None
        self._lock = asyncio.Lock()
        self.last_screenshot: Optional[str] = None

    @staticmethod
    def _validate_url(url: str) -> str:
        candidate = url.strip()
        if not candidate.startswith(("http://", "https://")):
            candidate = f"https://{candidate}"
        parsed = urlparse(candidate)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError(f"Only valid http/https URLs are permitted (got '{url}').")
        return candidate

    async def start(self, headless: Optional[bool] = None) -> dict[str, Any]:
        async with self._lock:
            if self._page is not None and not self._page.is_closed():
                return {
                    "ok": True,
                    "active": True,
                    "url": self._page.url,
                    "title": await self._page.title(),
                    "verified": True,
                    "message": "Browser session already active.",
                }

            from playwright.async_api import async_playwright

            cfg = get_settings()
            use_headless = cfg.jarvis_browser_headless if headless is None else headless
            self._playwright = await async_playwright().start()
            profile_dir = str(cfg.browser_profile_path)
            self._context = await self._playwright.chromium.launch_persistent_context(
                user_data_dir=profile_dir,
                headless=use_headless,
                viewport={"width": 1280, "height": 800},
            )
            self._page = self._context.pages[0] if self._context.pages else await self._context.new_page()
            return {
                "ok": True,
                "active": True,
                "headless": use_headless,
                "profile_dir": profile_dir,
                "url": self._page.url,
                "verified": True,
                "message": "Isolated Chromium browser started.",
            }

    async def _ensure_page(self):
        if self._page is None or self._page.is_closed():
            await self.start()
        return self._page

    async def navigate(self, url: str) -> dict[str, Any]:
        valid_url = self._validate_url(url)
        page = await self._ensure_page()
        response = await page.goto(valid_url, wait_until="domcontentloaded", timeout=30000)
        title = await page.title()
        current_url = page.url
        status_code = response.status if response else None
        text_excerpt = await page.evaluate("() => (document.body?.innerText || '').slice(0, 600)")
        return {
            "ok": True,
            "requested_url": valid_url,
            "current_url": current_url,
            "title": title,
            "status_code": status_code,
            "excerpt": text_excerpt.strip(),
            "verified": current_url.startswith("http"),
        }

    async def screenshot(self, filename: Optional[str] = None) -> dict[str, Any]:
        page = await self._ensure_page()
        cfg = get_settings()
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        safe_name = filename or f"browser_{ts}.png"
        if not safe_name.endswith(".png"):
            safe_name += ".png"
        safe_name = safe_name.replace("/", "_").replace("\\", "_")
        target = cfg.screenshot_dir_path / safe_name
        await page.screenshot(path=str(target), full_page=False)
        self.last_screenshot = f"/api/desktop/screenshots/{safe_name}"
        return {
            "ok": target.exists(),
            "filename": safe_name,
            "path": str(target),
            "url": self.last_screenshot,
            "page_url": page.url,
            "verified": target.exists() and target.stat().st_size > 0,
        }

    async def get_page_title(self) -> dict[str, Any]:
        page = await self._ensure_page()
        title = await page.title()
        return {"ok": True, "title": title, "verified": True}

    async def get_current_url(self) -> dict[str, Any]:
        page = await self._ensure_page()
        return {"ok": True, "url": page.url, "verified": True}

    async def click(self, selector: str) -> dict[str, Any]:
        page = await self._ensure_page()
        locator = page.locator(selector).first
        await locator.wait_for(state="visible", timeout=10000)
        await locator.click(timeout=10000)
        return {
            "ok": True,
            "selector": selector,
            "current_url": page.url,
            "verified": True,
        }

    async def type_text(self, selector: str, text: str) -> dict[str, Any]:
        page = await self._ensure_page()
        locator = page.locator(selector).first
        await locator.wait_for(state="visible", timeout=10000)
        await locator.fill(text, timeout=10000)
        return {
            "ok": True,
            "selector": selector,
            "typed_length": len(text),
            "verified": True,
        }

    async def scroll(self, direction: str = "down", amount: int = 500) -> dict[str, Any]:
        page = await self._ensure_page()
        delta = abs(amount) if direction.lower() == "down" else -abs(amount)
        await page.mouse.wheel(0, delta)
        return {
            "ok": True,
            "direction": direction,
            "amount": amount,
            "verified": True,
        }

    async def get_state(self) -> dict[str, Any]:
        if self._page is None or self._page.is_closed():
            return {
                "active": False,
                "url": None,
                "title": None,
                "last_screenshot": self.last_screenshot,
            }
        try:
            title = await self._page.title()
            url = self._page.url
        except Exception:
            title = None
            url = None
        return {
            "active": True,
            "url": url,
            "title": title,
            "last_screenshot": self.last_screenshot,
        }

    async def close(self) -> dict[str, Any]:
        async with self._lock:
            if self._context is not None:
                await self._context.close()
                self._context = None
                self._page = None
            if self._playwright is not None:
                await self._playwright.stop()
                self._playwright = None
            return {"ok": True, "active": False, "verified": True}


browser_manager = BrowserManager()
