from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.webhook import router as webhook_router
from app.api.dashboard import router as dashboard_router
from app.api.slack_interactions import router as slack_router
from app.api.tickets import router as tickets_router

app = FastAPI(
    title="NovaDesk AI Support Agent",
    description="Multi-agent RAG support with SQLite persistence, Slack escalation, and live WebSocket updates.",
    version="3.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(webhook_router,  tags=["Agent"])
app.include_router(dashboard_router, tags=["Dashboard"])
app.include_router(slack_router,    tags=["Slack"])
app.include_router(tickets_router,  tags=["Tickets"])

@app.get("/", tags=["Health"])
async def root():
    return {"status": "running", "version": "3.0.0", "db": "sqlite"}

@app.on_event("startup")
async def startup():
    # Init SQLite tables — fast, sync, done before first request
    from app.db.database import init_db
    init_db()
    # Pre-warm vectorstore
    from app.services.vectorstore import get_vectorstore
    print("Warming up vectorstore...")
    get_vectorstore()
    print("Ready.")
