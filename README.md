# NovaDesk — AI Customer Support System

A production-ready customer support application powered by GPT-4o, LangGraph, and RAG. Most questions are resolved instantly by the AI agent. Complex or sensitive issues are escalated to a human specialist with a full draft answer ready to approve or edit.

---

## What it does

**For customers**
- Submit a support ticket in seconds — no account needed to ask, but login saves your history
- Get an instant AI-generated answer for most questions (billing, features, troubleshooting)
- If your question needs a human, you receive a ticket reference and your dashboard updates live when the team replies — no page refresh needed

**For support teams**
- A private admin dashboard (login-gated) with live metrics: resolution rate, AI quality scores, average response time, hallucination rate
- A **Human Queue** showing every escalated ticket with the AI's draft answer pre-loaded — click "Load AI draft", edit if needed, and send — reply posts directly to Zendesk and notifies Slack
- A session **Activity Log** showing every event in real time over WebSocket

---

## Architecture

```
Customer browser
      │
      ▼
React frontend (Vite)
      │  REST + WebSocket (/api/*)
      ▼
FastAPI backend
      ├── LangGraph agent pipeline
      │     ├── Retrieval agent     — vector search (Chroma)
      │     ├── Generation agent    — GPT-4o answer
      │     ├── Evaluation agent    — hallucination + quality check (GPT-4o-mini)
      │     └── Manager agent       — routes to auto-send or escalate
      ├── Zendesk API               — creates and replies to tickets
      ├── Slack Block Kit           — escalation with Approve button
      ├── SQLite (WAL mode)         — persists all tickets and traces
      └── WebSocket /dashboard/ws  — live event stream to the frontend
```

---

## Project structure

```
react-support-dashboard/
├── ai-support-agent-frontend/        React + Vite frontend
│   ├── src/
│   │   ├── App.jsx                   Page router + WebSocket + session state
│   │   ├── App.css                   Full design system (tokens, components)
│   │   ├── api.js                    All fetch and WebSocket calls
│   │   └── components/
│   │       ├── Landing.jsx           Home page with two entry points
│   │       ├── CustomerAuth.jsx      Customer register / sign in
│   │       ├── CustomerPortal.jsx    Ticket list, detail, live reply view
│   │       ├── TicketForm.jsx        Ticket submission form
│   │       ├── ResultCard.jsx        Resolved / escalated result screen
│   │       ├── AdminLogin.jsx        Staff-only login screen
│   │       ├── AdminDashboard.jsx    Overview / Queue / Activity tabs
│   │       └── ProgressBar.jsx       Shared score bar component
│   ├── nginx.conf                    Proxies /api/* to FastAPI in Docker
│   ├── docker-entrypoint.sh          Injects runtime env vars into config.js
│   ├── Dockerfile
│   └── docker-compose.yml            Runs both frontend and backend together
│
└── ai-support-agent-v2-final/        FastAPI backend
    ├── app/
    │   ├── main.py                   App entry point, startup init
    │   ├── agents/
    │   │   ├── graph.py              LangGraph StateGraph definition
    │   │   ├── nodes.py              5 agent nodes
    │   │   └── state.py              Pydantic schemas + TicketState
    │   ├── api/
    │   │   ├── webhook.py            POST /ask, POST /webhook/zendesk
    │   │   ├── dashboard.py          GET /dashboard/full, WS /dashboard/ws
    │   │   ├── tickets.py            GET/POST /tickets/*
    │   │   └── slack_interactions.py POST /webhook/slack/interactions
    │   ├── db/
    │   │   └── database.py           SQLite with WAL, background thread writes
    │   ├── evaluation/
    │   │   └── evaluator.py          Hallucination detection + quality scoring
    │   ├── observability/
    │   │   └── tracer.py             Latency + token cost tracking
    │   └── services/
    │       ├── vectorstore.py        Chroma build + load
    │       ├── zendesk.py            Create ticket, post reply, close ticket
    │       ├── slack.py              Block Kit escalation message
    │       ├── escalation_store.py   In-memory escalation index
    │       └── notifications.py      WebSocket broadcast manager
    ├── data/docs/faq.md              Knowledge base (replace with your own)
    ├── Dockerfile
    ├── docker-compose.yml
    └── requirements.txt
```

---

## Quickstart

### Docker (recommended)

```bash
cd ai-support-agent-frontend

# Copy and fill in your keys
cp ../ai-support-agent-v2-final/.env.example ../ai-support-agent-v2-final/.env

docker compose up --build
```

| Service | URL |
|---------|-----|
| Customer portal | http://localhost:8080 |
| FastAPI (backend) | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |

---

### Local dev (two terminals)

**Terminal 1 — backend**
```bash
cd ai-support-agent-v2-final
pip install -r requirements.txt
cp .env.example .env          # fill in your keys
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — frontend**
```bash
cd ai-support-agent-frontend
npm install
cp .env.example .env          # VITE_API_BASE=/api is already set
npm run dev                   # http://localhost:5173
```

Vite proxies all `/api/*` requests to FastAPI on port 8000 automatically — no CORS issues.

---

## Environment variables

### Backend (`ai-support-agent-v2-final/.env`)

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | Your OpenAI API key |
| `ZENDESK_SUBDOMAIN` | Your Zendesk subdomain (e.g. `acme` for acme.zendesk.com) |
| `ZENDESK_EMAIL` | Zendesk agent email |
| `ZENDESK_API_TOKEN` | Zendesk API token (Admin → Apps & Integrations → APIs) |
| `SLACK_BOT_TOKEN` | Bot OAuth token starting with `xoxb-` (not `xapp-`) |
| `SLACK_SIGNING_SECRET` | App → Basic Information → Signing Secret |
| `SLACK_ESCALATION_CHANNEL` | Channel name without `#`, e.g. `support-escalations` |
| `CONFIDENCE_THRESHOLD` | Min confidence to auto-send (default `0.75`) |
| `HALLUCINATION_THRESHOLD` | Min hallucination score to pass (default `0.80`) |
| `QUALITY_THRESHOLD` | Min quality score to pass (default `0.70`) |
| `SQLITE_DB_PATH` | Path to SQLite file (default `data/novadesk.db`) |

### Frontend (`ai-support-agent-frontend/.env`)

| Variable | Description |
|----------|-------------|
| `VITE_API_BASE` | API base path — `/api` for both dev and Docker |
| `VITE_ADMIN_USERNAME` | Admin dashboard username |
| `VITE_ADMIN_PASSWORD` | Admin dashboard password |

> **Note on admin auth:** the admin login is a client-side-only gate — credentials are bundled into the JavaScript. For a public production deployment, replace this with a real server-side auth endpoint that returns a session token or JWT, and protect all `/dashboard/*` and `/tickets/*` routes behind it.

---

## Slack setup

The Approve & Send button in Slack requires two URLs configured in your Slack app:

1. Go to https://api.slack.com/apps → your app
2. **OAuth & Permissions** → Bot Token Scopes → add `chat:write`, `chat:write.public`
3. Install app to workspace → copy the **Bot User OAuth Token** (`xoxb-...`)
4. **Interactivity & Shortcuts** → enable → set Request URL:
   ```
   https://your-domain.com/api/webhook/slack/interactions
   ```
5. **Event Subscriptions** → enable → set Request URL:
   ```
   https://your-domain.com/api/webhook/slack/events
   ```

For local testing, use [ngrok](https://ngrok.com):
```bash
ngrok http 8000
# paste the https://xxx.ngrok.io URL above in place of your-domain.com
```

---

## Replacing the knowledge base

The AI answers questions based on `ai-support-agent-v2-final/data/docs/faq.md`. Replace this file with your own product documentation.

After replacing, delete the Chroma index so it rebuilds with your new content:
```bash
rm -rf ai-support-agent-v2-final/data/chroma
# then restart the backend
```

Or via Docker:
```bash
docker compose down -v   # removes volumes including chroma_data
docker compose up --build
```

---

## How the AI pipeline works

Every ticket submission runs through five agents in sequence:

```
Retrieval agent     → finds the 4 most relevant FAQ chunks (vector similarity)
         ↓
Generation agent    → GPT-4o writes a structured answer with confidence score
         ↓
Evaluation agent    → GPT-4o-mini checks for hallucinations and scores quality
         ↓
Manager agent       → routes based on 4 conditions (in order):
                        1. requires_human flag (billing / legal / refund)
                        2. hallucination detected
                        3. quality gate failed
                        4. confidence below threshold
         ↓
Auto-send agent     → posts reply to Zendesk, logs to DB
   OR
Escalation agent    → creates Zendesk ticket, sends Slack card with Approve button
```

All results are written to SQLite in a background thread — DB writes never block the WebSocket or the API response.

---

## Database

NovaDesk uses SQLite in WAL mode (Write-Ahead Logging) for concurrent reads and writes without blocking. Two tables:

- **tickets** — every ticket: question, answer, all evaluation scores, escalation reason, Zendesk ticket ID, status, human reply, timestamps
- **traces** — per-request observability: latency per agent step, token counts, estimated API cost

The DB is persisted in Docker via a named volume (`sqlite_data`). For PostgreSQL in production, the schema maps directly — swap the SQLite connection for `asyncpg` and the queries translate cleanly.

---

## Key API endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/ask` | Submit ticket — runs full AI pipeline, returns result |
| `POST` | `/webhook/zendesk` | Async webhook — returns 200 instantly, processes in background |
| `POST` | `/webhook/slack/interactions` | Receives Slack button clicks (Approve & Send) |
| `POST` | `/webhook/slack/events` | Slack URL verification challenge |
| `GET`  | `/tickets/escalated` | All escalated tickets with live status from DB |
| `POST` | `/tickets/human-reply` | Human agent sends reply from dashboard |
| `GET`  | `/dashboard/full` | All metrics in one call |
| `WS`   | `/dashboard/ws` | Live event stream over WebSocket |
| `GET`  | `/docs` | Swagger UI — interactive API testing |

---

## Production checklist

- [ ] Replace `VITE_ADMIN_USERNAME` / `VITE_ADMIN_PASSWORD` with real server-side auth
- [ ] Add HTTPS — use nginx with Let's Encrypt (`certbot --nginx -d yourdomain.com`)
- [ ] Replace `data/docs/faq.md` with your actual product documentation
- [ ] Set `SLACK_SIGNING_SECRET` to verify Slack requests aren't forged
- [ ] Configure Zendesk Trigger to call `/webhook/zendesk/agent-reply` when a human agent replies natively in Zendesk
- [ ] Point your domain's DNS at your server IP
- [ ] Test the full escalation flow end to end before going live