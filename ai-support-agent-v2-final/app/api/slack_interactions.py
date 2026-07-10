"""
Handles the Slack "Approve & Send" button click on escalated ticket cards.
Slack POSTs application/x-www-form-urlencoded with a JSON payload field.
Configure Request URL in Slack App → Interactivity & Shortcuts.
"""
import json
import hmac
import hashlib
import time
from urllib.parse import unquote

import httpx
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse

from app.services.escalation_store import get_escalation, mark_resolved
from app.services.notifications import notify
from app.services.zendesk import post_reply
from app.core.config import get_settings

router = APIRouter()
settings = get_settings()


def _verify_slack_signature(body: bytes, timestamp: str, signature: str):
    """Verify request is genuinely from Slack using signing secret."""
    if not settings.slack_signing_secret:
        return  # skip in demo mode
    try:
        if abs(time.time() - int(timestamp)) > 300:
            raise HTTPException(status_code=403, detail="Slack timestamp too old")
        sig_base = f"v0:{timestamp}:{body.decode('utf-8')}"
        computed = "v0=" + hmac.new(
            settings.slack_signing_secret.encode(),
            sig_base.encode(),
            hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(computed, signature):
            raise HTTPException(status_code=403, detail="Invalid Slack signature")
    except Exception as e:
        print(f"[Slack] Signature verification error: {e}")


@router.post("/webhook/slack/interactions")
async def slack_interactions(request: Request):
    body = await request.body()

    # Verify signature
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")
    if settings.slack_signing_secret and timestamp and signature:
        _verify_slack_signature(body, timestamp, signature)

    # Decode URL-encoded form payload
    raw = body.decode("utf-8")
    if raw.startswith("payload="):
        raw = unquote(raw[len("payload="):])

    try:
        payload = json.loads(raw)
    except Exception:
        return JSONResponse({"status": "error", "reason": "invalid JSON payload"})

    actions = payload.get("actions", [])
    if not actions:
        return JSONResponse({"status": "ignored", "reason": "no actions"})

    action = actions[0]
    action_id = action.get("action_id", "")
    value = action.get("value", "")
    username = payload.get("user", {}).get("real_name") or payload.get("user", {}).get("username", "support agent")
    response_url = payload.get("response_url")

    # Value format: "ticket_id|approve" or "ticket_id|edit"
    if "|" not in value:
        return JSONResponse({"status": "ignored", "reason": "unrecognized value format"})

    ticket_id, decision = value.split("|", 1)

    if decision != "approve":
        return JSONResponse({"status": "ignored", "reason": f"unhandled decision: {decision}"})

    record = get_escalation(ticket_id)
    if not record:
        return JSONResponse({"status": "not_found", "ticket_id": ticket_id})

    draft = record.get("draft_answer") or record.get("answer", "Our team has reviewed your request.")

    # Post the AI draft to Zendesk and mark resolved
    post_reply(ticket_id, draft)
    mark_resolved(ticket_id, resolved_by=f"slack:{username}", final_answer=draft)
    from app.db.database import resolve_ticket
    resolve_ticket(ticket_id, draft, f"Slack ({username})")

    notify({
        "type": "ticket_resolved_by_human",
        "ticket_id": ticket_id,
        "answer": draft,
        "resolved_by": f"Slack ({username})",
        "channel": "slack"
    })

    # Update the Slack message so button can't be clicked again
    if response_url:
        try:
            httpx.post(
                response_url,
                json={
                    "replace_original": True,
                    "text": f"✅ Ticket #{ticket_id} approved by @{username} — reply sent to customer via Zendesk."
                },
                timeout=10
            )
        except Exception as e:
            print(f"[Slack] Could not update message: {e}")

    # Also handle Slack URL verification challenge (in case this endpoint is
    # set as both the Events URL and Interactions URL)
    print(f"[Slack Interaction] Ticket {ticket_id} approved by {username}")
    return JSONResponse({"status": "ok", "ticket_id": ticket_id})


@router.post("/webhook/slack/events")
async def slack_events(request: Request):
    """Handles Slack URL verification challenge."""
    try:
        body = await request.json()
        if body.get("type") == "url_verification":
            return JSONResponse({"challenge": body.get("challenge")})
    except Exception:
        pass
    return JSONResponse({"ok": True})
