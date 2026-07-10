import os
import json
from datetime import datetime
from typing import Optional
from app.agents.state import SupportResponse, EvaluationResult

LOG_FILE = os.getenv("TICKET_LOG_PATH", "data/logs/ticket_log.jsonl")

def log_ticket(
    ticket_id: str,
    question: str,
    response: Optional[SupportResponse],
    evaluation: Optional[EvaluationResult],
    escalated: bool
):
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    record = {
        "timestamp": datetime.utcnow().isoformat(),
        "ticket_id": ticket_id,
        "question": question,
        "answer": response.answer if response else None,
        "confidence": response.confidence if response else 0,
        "escalated": escalated,
        # Evaluation fields
        "hallucination_score": evaluation.hallucination_score if evaluation else None,
        "hallucination_detected": evaluation.hallucination_detected if evaluation else None,
        "quality_score": evaluation.quality_score if evaluation else None,
        "passes_quality_gate": evaluation.passes_quality_gate if evaluation else None,
        "retrieval_score": evaluation.retrieval_score if evaluation else None,
        "improvement_suggestion": evaluation.improvement_suggestion if evaluation else None,
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(record) + "\n")

def get_all_logs() -> list:
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE) as f:
        return [json.loads(line) for line in f if line.strip()]

def get_eval_summary() -> dict:
    logs = get_all_logs()
    if not logs:
        return {}
    evaluated = [l for l in logs if l.get("hallucination_score") is not None]
    if not evaluated:
        return {}
    total = len(evaluated)
    hallucinated = sum(1 for l in evaluated if l.get("hallucination_detected"))
    avg_quality = sum(l.get("quality_score", 0) for l in evaluated) / total
    avg_hall = sum(l.get("hallucination_score", 0) for l in evaluated) / total
    return {
        "total_evaluated": total,
        "hallucination_rate_pct": round(hallucinated / total * 100, 1),
        "avg_hallucination_score": round(avg_hall, 2),
        "avg_quality_score": round(avg_quality, 2),
        "recent_evals": evaluated[-5:][::-1]
    }
