from typing import TypedDict, Optional, List
from pydantic import BaseModel, Field, ConfigDict
# ── Layer 1: Main response ──────────────────────────────────────────────────
class SupportResponse(BaseModel):
    answer: str = Field(description="The full answer to give the customer")
    confidence: float = Field(ge=0, le=1, description="Confidence this answer is correct")
    requires_human: bool = Field(description="True if billing/legal/refund or low confidence")
    sources_used: List[str] = Field(default_factory=list)
    reasoning: str = Field(description="Why confident or not")

# ── Layer 2: Evaluation results ─────────────────────────────────────────────
class EvaluationResult(BaseModel):
    # Hallucination detection
    hallucination_score: float = Field(ge=0, le=1, description="1.0 = fully grounded, 0.0 = hallucinated")
    hallucination_detected: bool
    unsupported_claims: List[str] = Field(default_factory=list)

    # Answer quality
    quality_score: float = Field(ge=0, le=1, description="Overall answer quality")
    completeness: float = Field(ge=0, le=1)
    clarity: float = Field(ge=0, le=1)
    relevance: float = Field(ge=0, le=1)

    # Retrieval accuracy
    retrieval_score: float = Field(ge=0, le=1, description="How relevant the retrieved docs were")
    docs_used_count: int = 0

    # Final verdict
    passes_quality_gate: bool
    improvement_suggestion: Optional[str] = None

# ── Layer 3: Observability trace ─────────────────────────────────────────────
class ObservabilityTrace(BaseModel):
    model_config = ConfigDict(
        protected_namespaces=()
    )

    trace_id: str
    ticket_id: str

    retrieval_latency_ms: float = 0
    generation_latency_ms: float = 0
    evaluation_latency_ms: float = 0
    total_latency_ms: float = 0

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0

    model_used: str = "gpt-4o"

    outcome: str = "pending"
# ── LangGraph shared state ──────────────────────────────────────────────────
class TicketState(TypedDict):
    ticket_id: str
    question: str
    requester_email: str
    retrieved_docs: list
    response: Optional[SupportResponse]
    evaluation: Optional[EvaluationResult]
    trace: Optional[ObservabilityTrace]
    escalated: bool
    error: Optional[str]
