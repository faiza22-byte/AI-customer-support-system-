"""
Observability Layer — tracks latency, token cost, and outcomes per request.
Writes to a structured JSONL trace log.
"""
import os
import json
import uuid
import time
from datetime import datetime
from typing import Optional
from app.agents.state import ObservabilityTrace

TRACE_LOG = os.getenv("TRACE_LOG_PATH", "data/logs/traces.jsonl")

# GPT-4o pricing (per 1K tokens, as of 2025)
COST_PER_1K = {
    "gpt-4o":       {"prompt": 0.005,  "completion": 0.015},
    "gpt-4o-mini":  {"prompt": 0.00015,"completion": 0.0006},
}

def new_trace(ticket_id: str) -> ObservabilityTrace:
    return ObservabilityTrace(
        trace_id=str(uuid.uuid4())[:8],
        ticket_id=ticket_id
    )

def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    rates = COST_PER_1K.get(model, COST_PER_1K["gpt-4o"])
    return (
        (prompt_tokens / 1000) * rates["prompt"] +
        (completion_tokens / 1000) * rates["completion"]
    )

def finalize_trace(trace: ObservabilityTrace, outcome: str) -> ObservabilityTrace:
    trace.outcome = outcome
    trace.total_latency_ms = (
        trace.retrieval_latency_ms +
        trace.generation_latency_ms +
        trace.evaluation_latency_ms
    )
    return trace

def save_trace(trace: ObservabilityTrace):
    os.makedirs(os.path.dirname(TRACE_LOG), exist_ok=True)
    record = trace.model_dump()
    record["timestamp"] = datetime.utcnow().isoformat()
    with open(TRACE_LOG, "a") as f:
        f.write(json.dumps(record) + "\n")

def get_all_traces() -> list:
    if not os.path.exists(TRACE_LOG):
        return []
    with open(TRACE_LOG) as f:
        return [json.loads(line) for line in f if line.strip()]

def get_ops_summary() -> dict:
    """Aggregate metrics for the AI Operations Dashboard."""
    traces = get_all_traces()
    if not traces:
        return {
            "total_requests": 0,
            "avg_latency_ms": 0,
            "total_cost_usd": 0,
            "auto_resolved_pct": 0,
            "escalated_pct": 0,
        }

    total = len(traces)
    resolved = sum(1 for t in traces if t.get("outcome") == "auto_resolved")
    escalated = sum(1 for t in traces if t.get("outcome") == "escalated")
    avg_latency = sum(t.get("total_latency_ms", 0) for t in traces) / total
    total_cost = sum(t.get("estimated_cost_usd", 0) for t in traces)
    total_tokens = sum(t.get("total_tokens", 0) for t in traces)

    return {
        "total_requests": total,
        "avg_latency_ms": round(avg_latency, 1),
        "avg_latency_sec": round(avg_latency / 1000, 2),
        "total_cost_usd": round(total_cost, 4),
        "total_tokens": total_tokens,
        "auto_resolved": resolved,
        "escalated": escalated,
        "auto_resolved_pct": round(resolved / total * 100, 1),
        "escalated_pct": round(escalated / total * 100, 1),
        "recent_traces": traces[-10:][::-1]
    }
