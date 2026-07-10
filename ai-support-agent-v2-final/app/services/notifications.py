"""
Pushes live events to the dashboard over WebSocket whenever something
happens in the pipeline that the frontend cares about in real time.
"""
import asyncio
from typing import List
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.active: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, event: dict):
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(event)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


def notify(event: dict):
    """Sync-friendly wrapper — safe to call from sync agent nodes."""
    try:
        # Python 3.10+ safe way to get the running loop
        loop = asyncio.get_running_loop()
        loop.create_task(manager.broadcast(event))
    except RuntimeError:
        # No running loop — we're outside async context, best-effort only
        print(f"[Notifications] No running event loop — skipping broadcast: {event.get('type','?')}")
