"""
Evaluation System — runs after generation, before routing.
Checks: hallucination | answer quality | retrieval accuracy
"""
import time
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from app.agents.state import EvaluationResult
from app.core.config import get_settings

settings = get_settings()

# ── Hallucination Detector ───────────────────────────────────────────────────
class HallucinationCheck(BaseModel):
    score: float = Field(ge=0, le=1, description="1.0=fully grounded, 0.0=fully hallucinated")
    hallucination_detected: bool
    unsupported_claims: list[str] = Field(
        default_factory=list,
        description="Specific claims in the answer NOT supported by context"
    )
    reasoning: str

# ── Quality Scorer ───────────────────────────────────────────────────────────
class QualityCheck(BaseModel):
    quality_score: float = Field(ge=0, le=1)
    completeness: float = Field(ge=0, le=1, description="Does it fully answer the question?")
    clarity: float = Field(ge=0, le=1, description="Is it clear and concise?")
    relevance: float = Field(ge=0, le=1, description="Is it relevant to what was asked?")
    improvement_suggestion: str = Field(description="One sentence on how to improve, or 'None'")

def evaluate_response(
    question: str,
    answer: str,
    context_docs: list,
    confidence: float
) -> EvaluationResult:
    """
    Run full evaluation pipeline:
    1. Hallucination detection (GPT-4o-mini — cheap classifier)
    2. Quality scoring (GPT-4o-mini)
    3. Retrieval accuracy (cosine similarity heuristic)
    Returns a complete EvaluationResult.
    """
    llm = ChatOpenAI(
        model="gpt-4o-mini",   # cheaper model for eval — intentional
        temperature=0,
        openai_api_key=settings.openai_api_key
    )

    context_text = "\n\n".join([doc.page_content for doc in context_docs])
    docs_count = len(context_docs)

    # ── Step 1: Hallucination detection ─────────────────────────────────────
    hall_parser = PydanticOutputParser(pydantic_object=HallucinationCheck)
    hall_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a hallucination detector for a customer support AI.
Your job: check if every claim in the ANSWER is supported by the CONTEXT.

Rules:
- If the answer says something NOT in the context → hallucination
- If the answer correctly paraphrases the context → grounded
- Specific numbers, dates, URLs must appear in context exactly
- Being conservative is fine — flag anything uncertain

{format_instructions}"""),
        ("human", "CONTEXT:\n{context}\n\nANSWER TO CHECK:\n{answer}")
    ])
    hall_chain = hall_prompt | llm | hall_parser

    try:
        hall_result = hall_chain.invoke({
            "context": context_text,
            "answer": answer,
            "format_instructions": hall_parser.get_format_instructions()
        })
    except Exception as e:
        hall_result = HallucinationCheck(
            score=0.5, hallucination_detected=True,
            unsupported_claims=["Evaluation failed"],
            reasoning=str(e)
        )

    # ── Step 2: Quality scoring ──────────────────────────────────────────────
    qual_parser = PydanticOutputParser(pydantic_object=QualityCheck)
    qual_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a quality evaluator for customer support responses.
Score the ANSWER on completeness, clarity, and relevance to the QUESTION.
Be strict — a 0.9+ score means this is genuinely excellent.

{format_instructions}"""),
        ("human", "QUESTION: {question}\n\nANSWER: {answer}")
    ])
    qual_chain = qual_prompt | llm | qual_parser

    try:
        qual_result = qual_chain.invoke({
            "question": question,
            "answer": answer,
            "format_instructions": qual_parser.get_format_instructions()
        })
    except Exception as e:
        qual_result = QualityCheck(
            quality_score=0.5, completeness=0.5,
            clarity=0.5, relevance=0.5,
            improvement_suggestion="Quality evaluation failed"
        )

    # ── Step 3: Retrieval accuracy (heuristic) ───────────────────────────────
    # Simple heuristic: more docs retrieved + high confidence = better retrieval
    # In production, replace with cosine similarity scores from Chroma
    retrieval_score = min(1.0, (docs_count / 4) * 0.7 + confidence * 0.3)

    # ── Step 4: Quality gate ─────────────────────────────────────────────────
    passes = (
        hall_result.score >= settings.hallucination_threshold and
        qual_result.quality_score >= settings.quality_threshold and
        not hall_result.hallucination_detected
    )

    return EvaluationResult(
        hallucination_score=hall_result.score,
        hallucination_detected=hall_result.hallucination_detected,
        unsupported_claims=hall_result.unsupported_claims,
        quality_score=qual_result.quality_score,
        completeness=qual_result.completeness,
        clarity=qual_result.clarity,
        relevance=qual_result.relevance,
        retrieval_score=round(retrieval_score, 2),
        docs_used_count=docs_count,
        passes_quality_gate=passes,
        improvement_suggestion=qual_result.improvement_suggestion
            if qual_result.improvement_suggestion != "None" else None
    )
