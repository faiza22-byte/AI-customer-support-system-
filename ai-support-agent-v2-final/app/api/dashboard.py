from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.services.notifications import manager
from app.db.database import get_dashboard_stats, get_all_tickets

router = APIRouter()


@router.websocket("/dashboard/ws")
async def dashboard_ws(websocket: WebSocket):
    """
    WebSocket endpoint for live events.
    DB is never touched here — pure in-memory broadcast.
    """
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@router.get("/dashboard/full")
async def get_full_dashboard():
    """Reads from SQLite — fast because WAL mode allows concurrent reads."""
    stats   = get_dashboard_stats()
    tickets = get_all_tickets(limit=5)

    if stats["tickets"]["total"] == 0:
        return {"message": "No tickets yet."}

    recent = [{
        "ticket_id":    t["ticket_id"],
        "question":     t["question"],
        "escalated":    bool(t["escalated"]),
        "status":       t["status"],
        "confidence":   t["confidence"],
        "quality_score": t["quality_score"],
        "timestamp":    t["created_at"],
    } for t in tickets]

    return {**stats, "recent_tickets": recent}


@router.get("/dashboard/stats")
async def get_stats():
    return get_dashboard_stats()
