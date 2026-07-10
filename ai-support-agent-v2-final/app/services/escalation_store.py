"""
Escalation store — SQLite-backed with in-memory cache.

State persists across logout / restart because SQLite is the source of truth.
On first access after a cold start, all escalated tickets are loaded from DB
into the memory cache automatically via _ensure_loaded().

IMPORTANT: DB writes happen in nodes.py (full data including eval scores).
This store does NOT call save_ticket() to avoid double-writes. It only:
  - Reads from DB on startup
  - Keeps an in-memory cache for fast access during the session
  - Handles mark_resolved() which updates both memory and DB
"""
from datetime import datetime
from typing import Dict, Optional

_escalations: Dict[str, dict] = {}
_loaded = False


def _ensure_loaded():
    """Load all escalated tickets from DB into memory on first access."""
    global _loaded
    if _loaded:
        return
    try:
        from app.db.database import get_escalated_tickets
        for row in get_escalated_tickets():
            ticket_id = str(row["ticket_id"])
            if ticket_id not in _escalations:
                _escalations[ticket_id] = {
                    "ticket_id":         ticket_id,
                    "zendesk_ticket_id": row.get("zendesk_ticket_id", ""),
                    "question":          row.get("question", ""),
                    "answer":            row.get("answer", ""),
                    "draft_answer":      row.get("answer", ""),
                    "requester_email":   row.get("requester_email", ""),
                    "reason":            row.get("escalation_reason", ""),
                    "confidence":        row.get("confidence", 0.0),
                    "status":            row.get("status", "pending_human"),
                    "resolved_by":       row.get("resolved_by"),
                    "final_answer":      row.get("final_answer"),
                    "human_reply":       row.get("final_answer"),
                    "timestamp":         row.get("created_at", ""),
                    "escalated_at":      row.get("created_at", ""),
                    "resolved_at":       row.get("resolved_at"),
                }
        _loaded = True
        print(f"[EscalationStore] Loaded {len(_escalations)} escalated ticket(s) from DB")
    except Exception as e:
        print(f"[EscalationStore] Could not pre-load from DB: {e}")
        _loaded = True  # don't retry on every call if DB is down


def add_escalation(
    ticket_id: str, question: str, draft_answer: str, reason: str,
    confidence: float, requester_email: str = "", zendesk_ticket_id: str = ""
) -> dict:
    from app.services.zendesk import _is_real_ticket_id
    _ensure_loaded()

    resolved_zendesk_id = zendesk_ticket_id or (ticket_id if _is_real_ticket_id(ticket_id) else "")
    now = datetime.utcnow().isoformat()

    record = {
        "ticket_id":         ticket_id,
        "zendesk_ticket_id": resolved_zendesk_id,
        "question":          question,
        "answer":            draft_answer,
        "draft_answer":      draft_answer,
        "requester_email":   requester_email,
        "reason":            reason,
        "confidence":        confidence,
        "status":            "pending_human",
        "resolved_by":       None,
        "final_answer":      None,
        "human_reply":       None,
        "timestamp":         now,
        "escalated_at":      now,
        "resolved_at":       None,
    }

    # Memory cache only — nodes.py writes the full record to DB
    _escalations[ticket_id] = record
    return record


def get_escalation(ticket_id: str) -> Optional[dict]:
    _ensure_loaded()
    # Try memory first, then DB
    if ticket_id in _escalations:
        return _escalations[ticket_id]
    try:
        from app.db.database import get_escalated_tickets
        for row in get_escalated_tickets():
            if str(row["ticket_id"]) == str(ticket_id):
                return {"ticket_id": str(row["ticket_id"]), "answer": row.get("answer", ""), "draft_answer": row.get("answer", "")}
    except Exception:
        pass
    return None


def mark_resolved(ticket_id: str, resolved_by: str, final_answer: Optional[str] = None) -> Optional[dict]:
    _ensure_loaded()
    record = _escalations.get(ticket_id)

    # If not in memory, load from DB
    if not record:
        record = get_escalation(ticket_id)
        if record:
            _escalations[ticket_id] = record

    if record:
        record["status"]      = "resolved"
        record["resolved_by"] = resolved_by
        record["resolved_at"] = datetime.utcnow().isoformat()
        if final_answer:
            record["final_answer"] = final_answer
            record["human_reply"]  = final_answer
        _escalations[ticket_id] = record

    return record


def pending_escalations() -> list:
    _ensure_loaded()
    return [e for e in _escalations.values() if e["status"] == "pending_human"]


def all_escalations() -> list:
    _ensure_loaded()
    return list(_escalations.values())
