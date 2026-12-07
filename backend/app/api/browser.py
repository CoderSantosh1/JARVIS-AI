from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel

from app.tools.browser import browser_manager

router = APIRouter(prefix="/api/browser", tags=["browser"])


class NavigateRequest(BaseModel):
    url: str


class ClickRequest(BaseModel):
    selector: str


class TypeRequest(BaseModel):
    selector: str
    text: str


class ScrollRequest(BaseModel):
    direction: str = "down"
    amount: int = 500


@router.get("/state")
async def browser_state():
    return await browser_manager.get_state()


@router.post("/start")
async def browser_start(headless: Optional[bool] = None):
    return await browser_manager.start(headless=headless)


@router.post("/navigate")
async def browser_navigate(req: NavigateRequest):
    return await browser_manager.navigate(req.url)


@router.post("/screenshot")
async def browser_screenshot():
    return await browser_manager.screenshot()


@router.post("/click")
async def browser_click(req: ClickRequest):
    return await browser_manager.click(req.selector)


@router.post("/type")
async def browser_type(req: TypeRequest):
    return await browser_manager.type_text(req.selector, req.text)


@router.post("/scroll")
async def browser_scroll(req: ScrollRequest):
    return await browser_manager.scroll(req.direction, req.amount)


@router.post("/close")
async def browser_close():
    return await browser_manager.close()
