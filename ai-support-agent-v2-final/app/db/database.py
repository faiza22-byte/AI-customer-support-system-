"""
Thin SQLite layer using stdlib sqlite3 only — no heavy ORM, no async driver.
All writes run in a ThreadPoolExecutor so the event loop (and WebSocket) are
never blocked. Reads use the same thread pool for consistency.

Design rule: DB code never calls notify() and notify() never calls DB code.
They are completely independent — DB failure cannot break live events.
"""
import os
import sqlite3
import threading
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

DB_PATH = os.getenv("SQLITE_DB_PATH", "data/sqlite/novadesk.db")
_lock   = threading.Lock()
_pool   = ThreadPoolExecutor(max_workers=2, thread_name_prefix="db-writer")


def _conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")   # WAL mode = concurrent reads + writes
    c.execute("PRAGMA synchronous=NORMAL") # fast enough, safe enough
    return c


def init_db():
    """Create tables on startup — idempotent."""
    with _lock, _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id           TEXT PRIMARY KEY,
            question            TEXT NOT NULL,
            category            TEXT,
            answer              TEXT,
            confidence          REAL DEFAULT 0,
            sources             TEXT DEFAULT '[]',
            escalated           INTEGER DEFAULT 0,
            escalation_reason   TEXT,
            zendesk_ticket_id   TEXT,
            requester_email     TEXT,
            requester_name      TEXT,
            -- evaluation
            hallucination_score    REAL,
            hallucination_detected INTEGER,
            quality_score          REAL,
            completeness           REAL,
            clarity                REAL,
            relevance              REAL,
            retrieval_score        REAL,
            passes_quality_gate    INTEGER,
            improvement_suggestion TEXT,
            -- resolution
            status              TEXT DEFAULT 'resolved',
            human_reply         TEXT,
            resolved_by         TEXT,
            resolved_at         TEXT,
            -- meta
            created_at          TEXT NOT NULL,
            updated_at          TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS traces (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id             TEXT NOT NULL REFERENCES tickets(ticket_id),
            trace_id              TEXT,
            retrieval_latency_ms  REAL DEFAULT 0,
            generation_latency_ms REAL DEFAULT 0,
            evaluation_latency_ms REAL DEFAULT 0,
            total_latency_ms      REAL DEFAULT 0,
            prompt_tokens         INTEGER DEFAULT 0,
            completion_tokens     INTEGER DEFAULT 0,
            total_tokens          INTEGER DEFAULT 0,
            estimated_cost_usd    REAL DEFAULT 0,
            outcome               TEXT DEFAULT 'pending',
            created_at            TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_tickets_created  ON tickets(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_tickets_escalated ON tickets(escalated, status);
        CREATE INDEX IF NOT EXISTS idx_traces_ticket    ON traces(ticket_id);
        """)
    print(f"[DB] SQLite ready — {DB_PATH}")


# ── Fire-and-forget write ──────────────────────────────────────────────────────
def _write_bg(fn, *args, **kwargs):
    """Submit a DB write to the thread pool. Never awaited — non-blocking."""
    _pool.submit(_safe_run, fn, args, kwargs)

def _safe_run(fn, args, kwargs):
    try:
        fn(*args, **kwargs)
    except Exception as e:
        print(f"[DB] Background write error: {e}")


# ── Ticket writes ──────────────────────────────────────────────────────────────
def _insert_ticket(
    ticket_id, question, category, answer, confidence, sources,
    escalated, escalation_reason, zendesk_ticket_id,
    requester_email, requester_name,
    hallucination_score, hallucination_detected, quality_score,
    completeness, clarity, relevance, retrieval_score,
    passes_quality_gate, improvement_suggestion, status
):
    now = datetime.utcnow().isoformat()
    with _lock, _conn() as c:
        c.execute("""
            INSERT OR REPLACE INTO tickets (
                ticket_id, question, category, answer, confidence, sources,
                escalated, escalation_reason, zendesk_ticket_id,
                requester_email, requester_name,
                hallucination_score, hallucination_detected, quality_score,
                completeness, clarity, relevance, retrieval_score,
                passes_quality_gate, improvement_suggestion,
                status, created_at, updated_at
            ) VALUES (
                ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
            )
        """, (
            ticket_id, question, category, answer, confidence,
            json.dumps(sources or []),
            1 if escalated else 0, escalation_reason, zendesk_ticket_id,
            requester_email, requester_name,
            hallucination_score, 1 if hallucination_detected else 0 if hallucination_detected is not None else None,
            quality_score, completeness, clarity, relevance, retrieval_score,
            1 if passes_quality_gate else 0 if passes_quality_gate is not None else None,
            improvement_suggestion,
            status, now, now
        ))
        c.commit()


def _insert_trace(
    ticket_id, trace_id, retrieval_ms, generation_ms, evaluation_ms,
    total_ms, prompt_tokens, completion_tokens, total_tokens, cost, outcome
):
    now = datetime.utcnow().isoformat()
    with _lock, _conn() as c:
        c.execute("""
            INSERT INTO traces (
                ticket_id, trace_id,
                retrieval_latency_ms, generation_latency_ms, evaluation_latency_ms,
                total_latency_ms, prompt_tokens, completion_tokens, total_tokens,
                estimated_cost_usd, outcome, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            ticket_id, trace_id, retrieval_ms, generation_ms, evaluation_ms,
            total_ms, prompt_tokens, completion_tokens, total_tokens, cost, outcome, now
        ))
        c.commit()


def _resolve_ticket(ticket_id, human_reply, resolved_by):
    now = datetime.utcnow().isoformat()
    with _lock, _conn() as c:
        c.execute("""
            UPDATE tickets
            SET status='resolved_by_human', human_reply=?, resolved_by=?, resolved_at=?, updated_at=?
            WHERE ticket_id=?
        """, (human_reply, resolved_by, now, now, ticket_id))
        c.commit()


# ── Public API — all non-blocking ─────────────────────────────────────────────
def save_ticket(
    ticket_id: str, question: str,
    category: Optional[str] = None,
    answer: Optional[str] = None,
    confidence: float = 0,
    sources: Optional[list] = None,
    escalated: bool = False,
    escalation_reason: Optional[str] = None,
    zendesk_ticket_id: Optional[str] = None,
    requester_email: Optional[str] = None,
    requester_name: Optional[str] = None,
    hallucination_score: Optional[float] = None,
    hallucination_detected: Optional[bool] = None,
    quality_score: Optional[float] = None,
    completeness: Optional[float] = None,
    clarity: Optional[float] = None,
    relevance: Optional[float] = None,
    retrieval_score: Optional[float] = None,
    passes_quality_gate: Optional[bool] = None,
    improvement_suggestion: Optional[str] = None,
):
    """Fire-and-forget. Returns immediately — DB write happens in background."""
    status = "pending_human" if escalated else "resolved"
    _write_bg(
        _insert_ticket,
        ticket_id, question, category, answer, confidence, sources,
        escalated, escalation_reason, zendesk_ticket_id,
        requester_email, requester_name,
        hallucination_score, hallucination_detected, quality_score,
        completeness, clarity, relevance, retrieval_score,
        passes_quality_gate, improvement_suggestion, status
    )


def save_trace(ticket_id: str, trace):
    """Fire-and-forget trace write."""
    if not trace:
        return
    _write_bg(
        _insert_trace,
        ticket_id,
        getattr(trace, 'trace_id', ''),
        getattr(trace, 'retrieval_latency_ms', 0),
        getattr(trace, 'generation_latency_ms', 0),
        getattr(trace, 'evaluation_latency_ms', 0),
        getattr(trace, 'total_latency_ms', 0),
        getattr(trace, 'prompt_tokens', 0),
        getattr(trace, 'completion_tokens', 0),
        getattr(trace, 'total_tokens', 0),
        getattr(trace, 'estimated_cost_usd', 0),
        'escalated' if getattr(trace, 'outcome', '') == 'escalated' else 'auto_resolved'
    )


def resolve_ticket(ticket_id: str, human_reply: str, resolved_by: str):
    """Fire-and-forget resolution update."""
    _write_bg(_resolve_ticket, ticket_id, human_reply, resolved_by)


# ── Reads — blocking but fast (SQLite reads are µs) ───────────────────────────
def get_all_tickets(limit: int = 100) -> list:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM tickets ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_escalated_tickets() -> list:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM tickets WHERE escalated=1 ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_tickets_by_email(email: str) -> list:
    """
    Every ticket a given customer has ever submitted, regardless of whether
    it was auto-resolved or escalated. This is what the customer portal
    should use to load "my tickets" — previously it relied purely on a
    single unscoped localStorage array shared across every account created
    in that browser, which meant tickets weren't tied to a real identity
    at all and never survived switching browsers/devices.
    """
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM tickets WHERE LOWER(requester_email) = LOWER(?) ORDER BY created_at DESC",
            (email,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_dashboard_stats() -> dict:
    with _conn() as c:
        total     = c.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] or 0
        escalated = c.execute("SELECT COUNT(*) FROM tickets WHERE escalated=1").fetchone()[0] or 0
        pending   = c.execute("SELECT COUNT(*) FROM tickets WHERE status='pending_human'").fetchone()[0] or 0
        avg_conf  = c.execute("SELECT AVG(confidence) FROM tickets").fetchone()[0] or 0
        avg_qual  = c.execute("SELECT AVG(quality_score) FROM tickets WHERE quality_score IS NOT NULL").fetchone()[0] or 0
        avg_hall  = c.execute("SELECT AVG(hallucination_score) FROM tickets WHERE hallucination_score IS NOT NULL").fetchone()[0] or 0
        hall_cnt  = c.execute("SELECT COUNT(*) FROM tickets WHERE hallucination_detected=1").fetchone()[0] or 0
        evaluated = c.execute("SELECT COUNT(*) FROM tickets WHERE hallucination_score IS NOT NULL").fetchone()[0] or 0

        # traces
        traces = c.execute("SELECT total_latency_ms, estimated_cost_usd, total_tokens, outcome FROM traces").fetchall()
        n_traces  = len(traces)
        avg_lat   = sum(t[0] for t in traces) / n_traces if n_traces else 0
        total_cost = sum(t[1] for t in traces)
        total_tok  = sum(t[2] for t in traces)

    auto_resolved = total - escalated
    return {
        "tickets": {
            "total":              total,
            "auto_resolved":      auto_resolved,
            "escalated":          escalated,
            "pending_human":      pending,
            "resolution_rate_pct": round(auto_resolved / total * 100, 1) if total else 0,
            "avg_confidence_pct": round(float(avg_conf) * 100, 1),
        },
        "evaluation": {
            "total_evaluated":       evaluated,
            "hallucination_rate_pct": round(hall_cnt / evaluated * 100, 1) if evaluated else 0,
            "avg_hallucination_score": round(float(avg_hall), 2),
            "avg_quality_score":      round(float(avg_qual), 2),
        },
        "observability": {
            "total_requests":  n_traces,
            "avg_latency_sec": round(avg_lat / 1000, 2),
            "total_cost_usd":  round(total_cost, 4),
            "total_tokens":    total_tok,
        }
    }
