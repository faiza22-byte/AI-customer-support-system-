"""
/tickets/* endpoints.

Resolution path:
  human_reply() -> post_reply(Zendesk) -> mark_resolved(memory) -> resolve_ticket(DB) -> notify(WebSocket)
"""
from fastapi import APIRouter
from pydantic import BaseModel

from app.services.escalation_store import all_escalations, mark_resolved
from app.services.notifications import notify
from app.services.zendesk import post_reply
from app.db.database import resolve_ticket, get_escalated_tickets as db_escalated, get_tickets_by_email

router = APIRouter()


def _normalise(ticket: dict) -> dict:
    """
    Ensure every ticket dict has the same field names regardless of
    whether it came from the in-memory store or SQLite.

    In-memory store uses:  draft_answer, timestamp
    SQLite uses:           answer,        created_at

    The frontend reads:    answer,        timestamp
    """
    t = dict(ticket)
    # draft_answer  → answer
    if "draft_answer" in t and "answer" not in t:
        t["answer"] = t.pop("draft_answer")
    elif "draft_answer" in t:
        t.pop("draft_answer")          # keep answer, drop duplicate
    # created_at → timestamp
    if "created_at" in t and "timestamp" not in t:
        t["timestamp"] = t["created_at"]
    elif "created_at" in t and "timestamp" in t:
        pass                            # keep both, frontend uses timestamp
    return t


class HumanReplyPayload(BaseModel):
    ticket_id: str
    reply: str
    agent_name: str = "Support Agent"
    zendesk_ticket_id: str = ""


@router.get("/tickets/escalated")
async def get_escalated_tickets():
    """
    Merges in-memory escalation store (source of truth for live session)
    with DB records (survives restarts). In-memory takes priority for
    current-session tickets; DB fills in past tickets after restart.
    Both are normalised to the same field shape before being returned.
    """
    memory_tickets = {str(t["ticket_id"]): _normalise(t) for t in all_escalations()}
    db_tickets     = {str(t["ticket_id"]): _normalise(t) for t in db_escalated()}

    # memory overrides DB for same ticket_id (memory has latest status)
    merged = {**db_tickets, **memory_tickets}
    sorted_tickets = sorted(
        merged.values(),
        key=lambda t: t.get("timestamp") or t.get("created_at") or "",
        reverse=True
    )

    return {"tickets": sorted_tickets}


@router.get("/tickets/by-email/{email}")
async def get_tickets_for_customer(email: str):
    """
    Real, persistent source of truth for "my tickets" in the customer
    portal — reads directly from SQLite by requester_email, rather than
    the frontend's previous approach of trusting a single unscoped
    localStorage array shared by every account created in that browser.

    Also merges in any live in-memory escalation status (same reasoning
    as /tickets/escalated above — memory reflects the latest resolution
    faster than a page that hasn't refetched yet).
    """
    db_tickets = {str(t["ticket_id"]): _normalise(t) for t in get_tickets_by_email(email)}

    memory_tickets = {
        str(t["ticket_id"]): _normalise(t)
        for t in all_escalations()
        if t.get("requester_email", "").lower() == email.lower()
    }

    merged = {**db_tickets, **memory_tickets}
    sorted_tickets = sorted(
        merged.values(),
        key=lambda t: t.get("timestamp") or t.get("created_at") or "",
        reverse=True
    )
    return {"tickets": sorted_tickets}


@router.post("/tickets/human-reply")
async def human_reply(payload: HumanReplyPayload):
    zendesk_id = payload.zendesk_ticket_id or payload.ticket_id

    # 1. Post to Zendesk
    post_reply(zendesk_id, payload.reply)

    # 2. Update in-memory store
    record = mark_resolved(
        payload.ticket_id,
        resolved_by=f"dashboard:{payload.agent_name}",
        final_answer=payload.reply
    )

    # 3. Update SQLite
    resolve_ticket(payload.ticket_id, payload.reply, f"Dashboard ({payload.agent_name})")

    # 4. Fire WebSocket event
    notify({
        "type": "ticket_resolved_by_human",
        "ticket_id": payload.ticket_id,
        "answer": payload.reply,
        "resolved_by": f"Dashboard ({payload.agent_name})",
        "channel": "dashboard"
    })

    if record is None:
        return {"status": "sent", "warning": "No matching in-memory record. Reply sent to Zendesk and DB updated."}
    return {"status": "sent", "ticket": _normalise(record)}
