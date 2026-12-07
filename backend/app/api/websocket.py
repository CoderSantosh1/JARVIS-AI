import asyncio
import json
from datetime import datetime, timezone
from typing import Any
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: list[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self.active_connections.append(websocket)
        await self.send_personal(
            websocket,
            "connection_established",
            {"message": "Connected to JARVIS AI backend", "clients": len(self.active_connections)},
        )

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)

    async def send_personal(
        self, websocket: WebSocket, event: str, data: dict[str, Any]
    ) -> None:
        payload = json.dumps(
            {
                "event": event,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": data,
            }
        )
        await websocket.send_text(payload)

    async def broadcast(self, event: str, data: dict[str, Any]) -> None:
        payload = json.dumps(
            {
                "event": event,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": data,
            }
        )
        async with self._lock:
            clients = list(self.active_connections)

        stale: list[WebSocket] = []
        for ws in clients:
            try:
                await ws.send_text(payload)
            except Exception:
                stale.append(ws)

        if stale:
            async with self._lock:
                for ws in stale:
                    if ws in self.active_connections:
                        self.active_connections.remove(ws)


ws_manager = ConnectionManager()
