import httpx
from app.core.config import get_settings

settings = get_settings()


def _is_real_ticket_id(ticket_id) -> bool:
    """Zendesk ticket IDs are always plain integers Zendesk assigns itself
    (e.g. 57, 1024) — never something Zendesk will accept from us. Tickets
    that come from the /ask live-preview flow (used by the React demo form)
    get IDs like 'T0101' so the UI has something to display before any real
    Zendesk ticket exists behind them. Those must never be sent to Zendesk's
    API — Zendesk would 400 with "id must be an integer", which is exactly
    the bug this guard exists to prevent."""
    return str(ticket_id).strip().isdigit()


def create_ticket(subject: str, description: str, requester_email: str = "", requester_name: str = "") -> str | None:
    """Creates a real Zendesk ticket so a human agent has something concrete
    to open and resolve. Used when a ticket needs to be escalated but didn't
    originate from a real Zendesk ticket to begin with (e.g. the live-preview
    form on the website) — without this, escalation had nothing real to flag.

    Returns the real numeric ticket ID Zendesk assigns, or None on failure
    (callers should treat None the same as "couldn't create it" and fall
    back to demo-only behavior rather than crash the whole pipeline)."""
    try:
        requester = {"name": requester_name.strip() or "Website visitor"}
        if requester_email:
            requester["email"] = requester_email
        r = httpx.post(
            f"https://{settings.zendesk_subdomain}.zendesk.com/api/v2/tickets.json",
            json={
                "ticket": {
                    "subject": subject[:120],
                    "comment": {"body": description, "public": False},
                    "requester": requester,
                    "tags": ["ai_agent", "auto_created"],
                }
            },
            auth=(f"{settings.zendesk_email}/token", settings.zendesk_api_token),
            timeout=10
        )
        r.raise_for_status()
        ticket_id = str(r.json()["ticket"]["id"])
        print(f"[Zendesk] Created real ticket #{ticket_id}")
        return ticket_id
    except Exception as e:
        print(f"[Zendesk] ERROR — failed to create ticket: {e}")
        return None


def post_reply(ticket_id, answer: str) -> bool:
    """Used both by the Auto-Send Agent and, after a human approves the AI's
    draft in Slack, by the Slack interaction handler — either way the
    customer-visible comment on the ticket looks identical.

    Returns True if a reply was actually posted to a real Zendesk ticket,
    False if it was skipped (demo ticket) or genuinely failed (in which
    case the real error is logged — not hidden behind a fake message)."""
    if not _is_real_ticket_id(ticket_id):
        print(f"[Zendesk] Skipped — '{ticket_id}' is not a real Zendesk ticket ID "
              f"(this is a demo/live-preview ticket with no Zendesk ticket behind it).")
        return False
    try:
        r = httpx.put(
            f"https://{settings.zendesk_subdomain}.zendesk.com/api/v2/tickets/{ticket_id}.json",
            json={"ticket": {"comment": {"body": answer, "public": True}, "status": "pending"}},
            auth=(f"{settings.zendesk_email}/token", settings.zendesk_api_token),
            timeout=10
        )
        r.raise_for_status()
        return True
    except Exception as e:
        print(f"[Zendesk] ERROR — failed to post reply to real ticket {ticket_id}: {e}")
        return False


def flag_for_escalation(ticket_id, reason: str) -> bool:
    """Called by the Escalation Agent so the ticket doesn't just sit quietly
    waiting for someone to notice the Slack message — it also gets tagged
    and reopened in Zendesk's own queue with an internal (non-customer-facing)
    note explaining why the AI didn't auto-resolve it.

    Returns True/False on the same terms as post_reply() above."""
    if not _is_real_ticket_id(ticket_id):
        print(f"[Zendesk] Skipped — '{ticket_id}' is not a real Zendesk ticket ID "
              f"(this is a demo/live-preview ticket with no Zendesk ticket behind it).")
        return False
    try:
        r = httpx.put(
            f"https://{settings.zendesk_subdomain}.zendesk.com/api/v2/tickets/{ticket_id}.json",
            json={
                "ticket": {
                    "comment": {"body": f"AI Support Agent escalation: {reason}", "public": False},
                    "status": "open",
                    "tags": ["ai_escalated"]
                }
            },
            auth=(f"{settings.zendesk_email}/token", settings.zendesk_api_token),
            timeout=10
        )
        r.raise_for_status()
        return True
    except Exception as e:
        print(f"[Zendesk] ERROR — failed to flag real ticket {ticket_id} for escalation: {e}")
        return False
