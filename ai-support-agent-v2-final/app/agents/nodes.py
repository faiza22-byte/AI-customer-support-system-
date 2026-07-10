"""
Multi-agent pipeline nodes:
  Manager Agent → coordinates the flow
  Retrieval Agent → fetches relevant docs
  Generation Agent → writes the answer
  Evaluation Agent → scores hallucination + quality
  Routing Agent → decides auto_send vs escalate
"""
import time
from pydantic import ValidationError
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from app.agents.state import TicketState, SupportResponse
from app.evaluation.evaluator import evaluate_response
from app.observability.tracer import calculate_cost, finalize_trace, save_trace
from app.services.vectorstore import get_vectorstore
from app.core.config import get_settings
import app.db.database as db

settings = get_settings()

# ── Agent 1: Retrieval Agent ─────────────────────────────────────────────────
def retrieval_agent(state: TicketState) -> TicketState:
    """Fetches top-4 semantically relevant chunks from the knowledge base."""
    trace = state.get("trace")
    t0 = time.time()

    vs = get_vectorstore()
    docs = vs.similarity_search(state["question"], k=4)

    if trace:
        trace.retrieval_latency_ms = round((time.time() - t0) * 1000, 1)

    print(f"[Retrieval Agent] Found {len(docs)} chunks for: '{state['question'][:55]}...'")
    return {**state, "retrieved_docs": docs, "trace": trace}

# ── Agent 2: Generation Agent ────────────────────────────────────────────────
def generation_agent(state: TicketState) -> TicketState:
    """Core LLM agent — generates a structured, sourced answer."""
    trace = state.get("trace")
    t0 = time.time()

    parser = PydanticOutputParser(pydantic_object=SupportResponse)
    context = "\n\n".join([doc.page_content for doc in state["retrieved_docs"]])

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a senior customer support agent for NovaDesk SaaS.
Answer using ONLY the provided FAQ context. Be concise and friendly.

STRICT RULES:
- Billing disputes, refunds, account deletion, legal matters → requires_human=true always
- If context doesn't clearly answer → confidence below 0.5, requires_human=true
- Never invent information not in context
- List the FAQ section titles you used in sources_used

{format_instructions}

FAQ Context:
{context}"""),
        ("human", "{question}")
    ])

    llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0.1,
        openai_api_key=settings.openai_api_key
    )

    chain = prompt | llm | parser

    try:
        response = chain.invoke({
            "question": state["question"],
            "context": context,
            "format_instructions": parser.get_format_instructions()
        })

        if trace:
            prompt_est = len(context) // 4 + len(state["question"]) // 4
            completion_est = len(response.answer) // 4
            trace.generation_latency_ms = round((time.time() - t0) * 1000, 1)
            trace.prompt_tokens += prompt_est
            trace.completion_tokens += completion_est
            trace.total_tokens = trace.prompt_tokens + trace.completion_tokens
            trace.estimated_cost_usd += calculate_cost("gpt-4o", prompt_est, completion_est)

        print(f"[Generation Agent] Confidence: {response.confidence:.2f} | Human: {response.requires_human}")
        return {**state, "response": response, "error": None, "trace": trace}

    except ValidationError as e:
        print(f"[Generation Agent] ValidationError → escalating: {e}")
        fallback = SupportResponse(
            answer="I wasn't able to generate a reliable answer.",
            confidence=0.0,
            requires_human=True,
            sources_used=[],
            reasoning=f"Validation failed: {str(e)[:80]}"
        )
        return {**state, "response": fallback, "error": str(e), "trace": trace}

# ── Agent 3: Evaluation Agent ────────────────────────────────────────────────
def evaluation_agent(state: TicketState) -> TicketState:
    """
    Runs the full evaluation pipeline:
    - Hallucination detection
    - Quality scoring
    - Retrieval accuracy
    - Quality gate decision
    """
    trace = state.get("trace")
    t0 = time.time()
    r = state.get("response")

    if not r:
        return state

    evaluation = evaluate_response(
        question=state["question"],
        answer=r.answer,
        context_docs=state["retrieved_docs"],
        confidence=r.confidence
    )

    if trace:
        eval_prompt_est = (len(r.answer) + len(state["question"])) // 4
        eval_completion_est = 100
        trace.evaluation_latency_ms = round((time.time() - t0) * 1000, 1)
        trace.prompt_tokens += eval_prompt_est
        trace.completion_tokens += eval_completion_est
        trace.total_tokens = trace.prompt_tokens + trace.completion_tokens
        trace.estimated_cost_usd += calculate_cost("gpt-4o-mini", eval_prompt_est, eval_completion_est)

    print(f"[Evaluation Agent] Hallucination: {evaluation.hallucination_score:.2f} | Quality: {evaluation.quality_score:.2f} | Gate: {'✅ PASS' if evaluation.passes_quality_gate else '❌ FAIL'}")
    return {**state, "evaluation": evaluation, "trace": trace}

# ── Manager Agent: Routing logic ─────────────────────────────────────────────
def route_after_evaluation(state: TicketState) -> str:
    """
    Manager Agent decision logic:
    - Escalate if requires_human
    - Escalate if hallucination detected
    - Escalate if quality gate fails
    - Escalate if confidence below threshold
    Otherwise: auto_send
    """
    r = state.get("response")
    ev = state.get("evaluation")

    if not r or not ev:
        return "escalate"
    if r.requires_human:
        print("[Manager Agent] → ESCALATE (requires human)")
        return "escalate"
    if ev.hallucination_detected:
        print("[Manager Agent] → ESCALATE (hallucination detected)")
        return "escalate"
    if not ev.passes_quality_gate:
        print("[Manager Agent] → ESCALATE (failed quality gate)")
        return "escalate"
    if r.confidence < settings.confidence_threshold:
        print("[Manager Agent] → ESCALATE (low confidence)")
        return "escalate"

    print("[Manager Agent] → AUTO SEND ✅")
    return "auto_send"

# ── Agent 4: Auto-Send Agent ─────────────────────────────────────────────────
def auto_send_agent(state: TicketState) -> TicketState:
    from app.services.zendesk import post_reply
    from app.services.logger import log_ticket
    from app.services.notifications import notify

    r = state.get("response")
    ev = state.get("evaluation")

    post_reply(state["ticket_id"], r.answer)

    trace = state.get("trace")
    if trace:
        finalize_trace(trace, "auto_resolved")
        save_trace(trace)

    # ── SAVE TO SQLITE ────────────────────────────────────────────────────────
    db.save_ticket(
        ticket_id=state["ticket_id"],
        question=state["question"],
        category=r.sources_used[0] if r.sources_used else None,
        answer=r.answer,
        confidence=r.confidence,
        sources=r.sources_used,
        escalated=False,
        escalation_reason=None,
        zendesk_ticket_id=state.get("ticket_id"),
        requester_email=state.get("requester_email", ""),
        requester_name=state.get("requester_name", ""),
        hallucination_score=ev.hallucination_score if ev else None,
        hallucination_detected=ev.hallucination_detected if ev else None,
        quality_score=ev.quality_score if ev else None,
        completeness=ev.completeness if ev else None,
        clarity=ev.clarity if ev else None,
        relevance=ev.relevance if ev else None,
        retrieval_score=ev.retrieval_score if ev else None,
        passes_quality_gate=ev.passes_quality_gate if ev else None,
        improvement_suggestion=ev.improvement_suggestion if ev else None,
    )
    if trace:
        db.save_trace(state["ticket_id"], trace)
    # ─────────────────────────────────────────────────────────────────────────

    log_ticket(
        ticket_id=state["ticket_id"],
        question=state["question"],
        response=r,
        evaluation=ev,
        escalated=False
    )

    notify({
        "type": "ticket_auto_resolved",
        "ticket_id": state["ticket_id"],
        "question": state["question"],
        "answer": r.answer,
        "confidence": r.confidence
    })

    print(f"[Auto-Send Agent] ✅ Replied to ticket {state['ticket_id']}")
    return {**state, "escalated": False}

# ── Agent 5: Escalation Agent ────────────────────────────────────────────────
def escalation_agent(state: TicketState) -> TicketState:
    """
    Escalates to BOTH Zendesk and Slack, not just Slack:
      - Zendesk: ticket is tagged 'ai_escalated', reopened, and gets an
        internal note, so it surfaces in the normal agent queue even if
        nobody sees the Slack message.
      - Slack: posts the AI's draft with an "Approve & Send" button so a
        human can answer it from Slack in one tap.
    The ticket is remembered in escalation_store until a human resolves it
    (via the Slack button, or by answering directly in Zendesk), and the
    dashboard is notified in real time at every step of this handoff.
    """
    from app.services.slack import send_escalation
    from app.services.zendesk import flag_for_escalation, create_ticket, _is_real_ticket_id
    from app.services.logger import log_ticket
    from app.services.escalation_store import add_escalation
    from app.services.notifications import notify

    r = state.get("response")
    ev = state.get("evaluation")

    escalation_reason = "Unknown"
    if r and r.requires_human:
        escalation_reason = "Requires human (billing/refund/legal)"
    elif ev and ev.hallucination_detected:
        escalation_reason = f"Hallucination detected (score: {ev.hallucination_score:.2f})"
    elif ev and not ev.passes_quality_gate:
        escalation_reason = f"Failed quality gate (quality: {ev.quality_score:.2f})"
    elif r and r.confidence < settings.confidence_threshold:
        escalation_reason = f"Low confidence ({r.confidence:.2f})"

    draft_answer = r.answer if r else "No draft"

    ticket_id = state["ticket_id"]
    zendesk_ticket_id = ""
    if _is_real_ticket_id(ticket_id):
        zendesk_ticket_id = ticket_id
    else:
        created_id = create_ticket(
            subject=state["question"][:120],
            description=state["question"],
            requester_email=state.get("requester_email", ""),
        )
        if created_id:
            zendesk_ticket_id = created_id
            ticket_id = created_id

    flag_for_escalation(ticket_id, escalation_reason)

    send_escalation(
        ticket_id=ticket_id,
        question=state["question"],
        draft_answer=draft_answer,
        confidence=r.confidence if r else 0.0,
        reasoning=escalation_reason,
        evaluation=ev
    )

    add_escalation(
        ticket_id=ticket_id,
        question=state["question"],
        draft_answer=draft_answer,
        reason=escalation_reason,
        confidence=r.confidence if r else 0.0,
        requester_email=state.get("requester_email", ""),
        zendesk_ticket_id=zendesk_ticket_id
    )

    trace = state.get("trace")
    if trace:
        finalize_trace(trace, "escalated")
        save_trace(trace)

    # ── SAVE TO SQLITE ────────────────────────────────────────────────────────
    db.save_ticket(
        ticket_id=ticket_id,
        question=state["question"],
        category=r.sources_used[0] if r and r.sources_used else None,
        answer=draft_answer,
        confidence=r.confidence if r else 0.0,
        sources=r.sources_used if r else [],
        escalated=True,
        escalation_reason=escalation_reason,
        zendesk_ticket_id=zendesk_ticket_id,
        requester_email=state.get("requester_email", ""),
        requester_name=state.get("requester_name", ""),
        hallucination_score=ev.hallucination_score if ev else None,
        hallucination_detected=ev.hallucination_detected if ev else None,
        quality_score=ev.quality_score if ev else None,
        completeness=ev.completeness if ev else None,
        clarity=ev.clarity if ev else None,
        relevance=ev.relevance if ev else None,
        retrieval_score=ev.retrieval_score if ev else None,
        passes_quality_gate=ev.passes_quality_gate if ev else None,
        improvement_suggestion=ev.improvement_suggestion if ev else None,
    )
    if trace:
        db.save_trace(ticket_id, trace)
    # ─────────────────────────────────────────────────────────────────────────

    log_ticket(
        ticket_id=ticket_id,
        question=state["question"],
        response=r,
        evaluation=ev,
        escalated=True
    )

    notify({
        "type": "ticket_escalated",
        "ticket_id": ticket_id,
        "question": state["question"],
        "draft_answer": draft_answer,
        "reason": escalation_reason,
        "confidence": r.confidence if r else 0.0,
        "channels": ["zendesk", "slack"]
    })

    print(f"[Escalation Agent] 🔴 Ticket {ticket_id} escalated to Zendesk + Slack → {escalation_reason}")
    return {**state, "escalated": True, "ticket_id": ticket_id}
