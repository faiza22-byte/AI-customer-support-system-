from fastapi import APIRouter, BackgroundTasks, Request
from pydantic import BaseModel
from app.agents.graph import support_agent
from app.observability.tracer import new_trace
from app.services.escalation_store import mark_resolved
from app.services.notifications import notify

router = APIRouter()


class TicketPayload(BaseModel):
    ticket_id: str
    question: str
    requester_email: str = ""
    requester_name: str = ""
    category: str = ""


class ZendeskAgentReplyPayload(BaseModel):
    ticket_id: str
    status: str = ""
    agent_name: str = ""
    comment: str = ""


async def process_ticket(ticket_id: str, question: str, requester_email: str = "", category: str = ""):
    print(f"\n{'='*55}")
    print(f"[Pipeline] Ticket {ticket_id}: {question[:55]}...")
    trace = new_trace(ticket_id)
    initial_state = {
        "ticket_id": ticket_id,
        "question": question,
        "requester_email": requester_email,
        "retrieved_docs": [],
        "response": None,
        "evaluation": None,
        "trace": trace,
        "escalated": False,
        "error": None
    }
    final_state = support_agent.invoke(initial_state)
    escalated = final_state.get("escalated", False)

    # No DB write here — auto_send_agent/escalation_agent (inside the graph)
    # already persisted this ticket with db.save_ticket() before returning.
    # This function used to *also* save it here, using the original
    # `ticket_id` param — but escalation_agent sometimes reassigns the
    # ticket's id to a real Zendesk-created numeric id internally (when the
    # question came in without one already). That mismatch meant this
    # redundant call created a second, orphaned row under the old id that
    # Zendesk's resolution webhook could never reach (it only ever
    # references the real id) — so it showed up in Admin stuck at
    # "pending" forever, right next to the real ticket that resolved fine.

    status = "ESCALATED" if escalated else "AUTO-RESOLVED"
    print(f"[Pipeline] Ticket {final_state.get('ticket_id', ticket_id)} → {status}")
    print(f"{'='*55}\n")


@router.post("/webhook/zendesk")
async def zendesk_webhook(payload: TicketPayload, background_tasks: BackgroundTasks):
    background_tasks.add_task(
        process_ticket, payload.ticket_id, payload.question,
        payload.requester_email, payload.category
    )
    return {"status": "received", "ticket_id": payload.ticket_id}


RESOLVED_ZENDESK_STATUSES = {"solved", "closed"}


@router.post("/webhook/zendesk/agent-reply")
async def zendesk_agent_reply(payload: ZendeskAgentReplyPayload):
    # Zendesk triggers commonly fire on ANY agent activity on a ticket —
    # a public reply, an internal note, a clarifying question — not only
    # when the ticket is actually solved. This endpoint used to treat every
    # single call as a full resolution regardless of `payload.status`, so a
    # ticket showed "Resolved · Human" the moment an agent touched it at
    # all, even while it was still genuinely open/pending in Zendesk.
    # Only resolve when Zendesk's own ticket status says it's actually done.
    if payload.status.strip().lower() not in RESOLVED_ZENDESK_STATUSES:
        return {
            "status": "ignored",
            "reason": f"Zendesk ticket status is '{payload.status or '(none sent)'}', not solved/closed — leaving as pending."
        }

    record = mark_resolved(
        payload.ticket_id,
        resolved_by=f"zendesk:{payload.agent_name or 'agent'}",
        final_answer=payload.comment or None
    )
    if record is not None:
        # Always keep the `tickets` table (what Admin Dashboard reads) in
        # sync with escalation_store's resolution — this used to only run
        # `if payload.comment:`, so a Zendesk trigger that fires without
        # comment text (e.g. an agent just clicking "Solved" with no public
        # reply) never updated the tickets table, and Admin kept showing
        # "pending" forever even though the ticket really was resolved.
        from app.db.database import resolve_ticket
        reply_text = payload.comment or record.get("human_reply") or "Resolved in Zendesk (no reply text provided)."
        resolve_ticket(payload.ticket_id, reply_text, f"Zendesk ({payload.agent_name or 'agent'})")
    notify({
        "type": "ticket_resolved_by_human",
        "ticket_id": payload.ticket_id,
        "answer": payload.comment,
        "resolved_by": f"Zendesk ({payload.agent_name or 'agent'})",
        "channel": "zendesk"
    })
    return {"status": "ok", "had_pending_escalation": record is not None}


@router.post("/webhook/slack/events")
async def slack_events(request: Request):
    try:
        body = await request.json()
        if body.get("type") == "url_verification":
            from fastapi.responses import JSONResponse
            return JSONResponse({"challenge": body.get("challenge")})
    except Exception:
        pass
    from fastapi.responses import JSONResponse
    return JSONResponse({"ok": True})


@router.post("/ask")
async def ask(payload: TicketPayload):
    trace = new_trace(payload.ticket_id)
    initial_state = {
        "ticket_id": payload.ticket_id,
        "question": payload.question,
        "requester_email": payload.requester_email,
        "retrieved_docs": [],
        "response": None,
        "evaluation": None,
        "trace": trace,
        "escalated": False,
        "error": None
    }
    final_state = support_agent.invoke(initial_state)
    r  = final_state.get("response")
    ev = final_state.get("evaluation")
    ft = final_state.get("trace")
    escalated = final_state.get("escalated", False)

    # No DB write here — see the comment in process_ticket() above for why
    # this used to duplicate the ticket under the wrong id whenever
    # escalation_agent reassigned it to a real Zendesk-created ticket id.
    # auto_send_agent/escalation_agent already saved this ticket correctly.

    return {
        "ticket_id": final_state.get("ticket_id", payload.ticket_id),
        "answer": r.answer if r else "No answer generated",
        "confidence": r.confidence if r else 0,
        "escalated": escalated,
        "requires_human": r.requires_human if r else True,
        "sources": r.sources_used if r else [],
        "evaluation": {
            "hallucination_score": ev.hallucination_score if ev else None,
            "hallucination_detected": ev.hallucination_detected if ev else None,
            "quality_score": ev.quality_score if ev else None,
            "completeness": ev.completeness if ev else None,
            "clarity": ev.clarity if ev else None,
            "relevance": ev.relevance if ev else None,
            "retrieval_score": ev.retrieval_score if ev else None,
            "passes_quality_gate": ev.passes_quality_gate if ev else None,
            "improvement_suggestion": ev.improvement_suggestion if ev else None,
            "unsupported_claims": ev.unsupported_claims if ev else []
        } if ev else None,
        "trace": {
            "trace_id": ft.trace_id if ft else trace.trace_id,
            "total_latency_ms": ft.total_latency_ms if ft else 0,
            "total_tokens": ft.total_tokens if ft else 0,
            "estimated_cost_usd": ft.estimated_cost_usd if ft else 0,
        }
    }
