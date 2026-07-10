import streamlit as st
import requests
import json
import os
import time
from datetime import datetime

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="NovaDesk Support",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

API_BASE = os.getenv("API_BASE", "http://localhost:8000")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

# ── Global styles ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
* { font-family: 'Inter', sans-serif !important; box-sizing: border-box; }
#MainMenu, footer, header { visibility: hidden; }
.stApp { background: #F7F8FC; }
section[data-testid="stSidebar"] { display: none; }

/* Top nav */
.topnav {
    background: #fff;
    border-bottom: 1px solid #E5E7EB;
    padding: 0 40px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 60px;
    margin: -1rem -1rem 0 -1rem;
}
.topnav-logo { font-size: 17px; font-weight: 800; color: #111827; }
.topnav-logo span { color: #2563EB; }
.topnav-tabs { display: flex; gap: 4px; }
.topnav-tab {
    padding: 6px 16px; border-radius: 8px; font-size: 13px;
    font-weight: 500; cursor: pointer; border: none; background: transparent;
    color: #6B7280;
}
.topnav-tab.active { background: #EEF2FF; color: #2563EB; font-weight: 600; }

/* Cards */
.card {
    background: #fff;
    border: 1px solid #E5E7EB;
    border-radius: 16px;
    padding: 28px;
}
.card-sm {
    background: #fff;
    border: 1px solid #E5E7EB;
    border-radius: 12px;
    padding: 20px;
}

/* Stat cards */
.stat { text-align: center; }
.stat-val { font-size: 32px; font-weight: 800; color: #111827; margin: 0; line-height: 1; }
.stat-label { font-size: 12px; color: #9CA3AF; margin-top: 6px; font-weight: 500; text-transform: uppercase; letter-spacing: .05em; }
.stat-sub { font-size: 12px; margin-top: 4px; font-weight: 500; }
.green { color: #059669; } .red { color: #DC2626; } .blue { color: #2563EB; } .amber { color: #D97706; }

/* Ticket submit form */
.form-label { font-size: 13px; font-weight: 600; color: #374151; margin-bottom: 6px; display: block; }
.stTextInput input, .stTextArea textarea, .stSelectbox select {
    background: #F9FAFB !important;
    border: 1.5px solid #E5E7EB !important;
    border-radius: 10px !important;
    color: #111827 !important;
    font-size: 14px !important;
    padding: 10px 14px !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #2563EB !important;
    box-shadow: 0 0 0 3px rgba(37,99,235,.1) !important;
}
.stButton > button {
    background: #2563EB !important;
    color: #fff !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    border-radius: 10px !important;
    border: none !important;
    padding: 12px 28px !important;
    width: 100% !important;
}
.stButton > button:hover { background: #1D4ED8 !important; }

/* Resolved card */
.resolved-card {
    background: #F0FDF4;
    border: 1.5px solid #BBF7D0;
    border-radius: 16px;
    padding: 28px;
    text-align: center;
}
.resolved-icon { font-size: 48px; margin-bottom: 12px; }
.resolved-title { font-size: 20px; font-weight: 700; color: #065F46; margin-bottom: 8px; }
.resolved-sub { font-size: 14px; color: #047857; margin-bottom: 20px; }
.answer-box {
    background: #fff;
    border: 1px solid #D1FAE5;
    border-radius: 12px;
    padding: 20px;
    text-align: left;
    font-size: 14px;
    color: #1F2937;
    line-height: 1.7;
    margin-top: 16px;
}

/* Escalated card */
.escalated-card {
    background: #FFFBEB;
    border: 1.5px solid #FDE68A;
    border-radius: 16px;
    padding: 28px;
    text-align: center;
}
.escalated-icon { font-size: 48px; margin-bottom: 12px; }
.escalated-title { font-size: 20px; font-weight: 700; color: #92400E; margin-bottom: 8px; }
.escalated-sub { font-size: 14px; color: #B45309; line-height: 1.6; }
.ticket-ref {
    display: inline-block;
    background: #fff;
    border: 1px solid #FDE68A;
    border-radius: 8px;
    padding: 8px 20px;
    font-size: 13px;
    font-weight: 700;
    color: #92400E;
    margin-top: 16px;
    letter-spacing: .05em;
}

/* Sources */
.source-chip {
    display: inline-block;
    background: #EEF2FF;
    color: #3730A3;
    border-radius: 6px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 500;
    margin: 3px 3px 3px 0;
}

/* Score pill */
.score-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: #F9FAFB;
    border: 1px solid #E5E7EB;
    border-radius: 20px;
    padding: 4px 12px;
    font-size: 12px;
    font-weight: 600;
    color: #374151;
    margin: 3px;
}

/* Ticket history table */
.trow {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 14px 0;
    border-bottom: 1px solid #F3F4F6;
}
.trow:last-child { border-bottom: none; }
.tstatus {
    width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0;
}
.tq { flex: 1; font-size: 13px; color: #374151; font-weight: 500; }
.ttime { font-size: 12px; color: #9CA3AF; white-space: nowrap; }
.tbadge {
    font-size: 11px; font-weight: 600; padding: 3px 10px;
    border-radius: 20px; white-space: nowrap;
}
.tbadge-green { background: #D1FAE5; color: #065F46; }
.tbadge-amber { background: #FEF3C7; color: #92400E; }

/* Progress bar */
.pbar-wrap { margin: 8px 0; }
.pbar-row { display: flex; justify-content: space-between; font-size: 12px; color: #6B7280; margin-bottom: 5px; }
.pbar-bg { background: #F3F4F6; border-radius: 99px; height: 7px; }
.pbar-fill { height: 7px; border-radius: 99px; transition: width .4s; }

/* Info box */
.infobox {
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    border-radius: 10px;
    padding: 14px 16px;
    font-size: 13px;
    color: #1E40AF;
    line-height: 1.6;
    margin-top: 12px;
}

/* Admin entry link — deliberately quiet, not a customer nav item */
.admin-entry {
    font-size: 12px;
    color: #C1C5CE;
    text-decoration: none;
}

/* Admin bar — visually distinct from the customer-facing header */
.adminbar {
    background: #111827;
    border-radius: 14px;
    padding: 18px 28px;
    margin-bottom: 22px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}
.adminbar-left { display: flex; align-items: center; gap: 12px; }
.adminbar-badge {
    background: #2563EB;
    color: #fff;
    font-size: 10.5px;
    font-weight: 800;
    letter-spacing: .08em;
    padding: 4px 10px;
    border-radius: 6px;
}
.adminbar-title { color: #fff; font-size: 15px; font-weight: 700; }
.adminbar-sub { color: #9CA3AF; font-size: 12px; margin-top: 1px; }

/* Admin login card */
.admin-login-card {
    background: #fff;
    border: 1px solid #E5E7EB;
    border-radius: 20px;
    padding: 48px 44px;
    max-width: 400px;
    margin: 60px auto 0;
    text-align: center;
    box-shadow: 0 4px 24px rgba(17,24,39,.06);
}
.admin-login-icon {
    width: 56px; height: 56px; background: #111827; border-radius: 14px;
    display: flex; align-items: center; justify-content: center;
    font-size: 24px; margin: 0 auto 20px;
}
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "page" not in st.session_state:
    st.session_state.page = "support"
if "ticket_counter" not in st.session_state:
    st.session_state.ticket_counter = 100
if "history" not in st.session_state:
    st.session_state.history = []
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False

# ── Helpers ───────────────────────────────────────────────────────────────────
def call_ask(question, ticket_id):
    try:
        r = requests.post(
            f"{API_BASE}/ask",
            json={"ticket_id": ticket_id, "question": question},
            timeout=90
        )
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def fetch_dashboard():
    try:
        r = requests.get(f"{API_BASE}/dashboard/full", timeout=10)
        return r.json()
    except:
        return {}

def pbar(label, val, color="#2563EB"):
    pct = int((val or 0) * 100)
    st.markdown(f"""
    <div class="pbar-wrap">
        <div class="pbar-row"><span>{label}</span><span style="font-weight:600;color:#111827;">{pct}%</span></div>
        <div class="pbar-bg"><div class="pbar-fill" style="width:{pct}%;background:{color};"></div></div>
    </div>""", unsafe_allow_html=True)

# ── Top Nav ───────────────────────────────────────────────────────────────────
# Customer-facing header only. No operational/admin controls live here —
# that's deliberate, so nothing developer-facing ever surfaces in the customer flow.
col_logo, col_admin = st.columns([6, 1])
with col_logo:
    st.markdown("""
    <div class="topnav">
        <div class="topnav-logo">Nova<span>Desk</span> Support</div>
        <div style="font-size:13px;color:#6B7280;">AI-Powered Customer Support</div>
    </div>
    """, unsafe_allow_html=True)
with col_admin:
    st.markdown("<div style='height:60px;display:flex;align-items:center;justify-content:flex-end;margin:-1rem -1rem 0 0;'>", unsafe_allow_html=True)
    if st.button("Admin", key="admin_entry", help="Staff access only"):
        st.session_state.page = "dashboard" if st.session_state.admin_authenticated else "admin_gate"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════
# PAGE 1 — CUSTOMER SUPPORT PORTAL
# ════════════════════════════════════════════════════════
if st.session_state.page == "support":

    # After submission — show result
    if st.session_state.last_result:
        result = st.session_state.last_result
        escalated = result.get("escalated", False)
        ev = result.get("evaluation") or {}
        ticket_ref = result.get("ticket_id", "T0001")

        if not escalated:
            # ── AUTO-RESOLVED ─────────────────────────────────────────────────
            left, right = st.columns([3, 2], gap="large")

            with left:
                st.markdown(f"""
                <div class="resolved-card">
                    <div class="resolved-icon">✅</div>
                    <div class="resolved-title">We found your answer!</div>
                    <div class="resolved-sub">Our AI assistant resolved your question instantly.</div>
                    <div class="answer-box">{result.get('answer','')}</div>
                </div>
                """, unsafe_allow_html=True)

                # Sources
                if result.get("sources"):
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.markdown("<p style='font-size:12px;font-weight:600;color:#6B7280;text-transform:uppercase;letter-spacing:.05em;'>Sources used</p>", unsafe_allow_html=True)
                    chips = " ".join([f"<span class='source-chip'>📄 {s}</span>" for s in result["sources"]])
                    st.markdown(chips, unsafe_allow_html=True)

            with right:
                st.markdown("<p style='font-size:13px;font-weight:600;color:#374151;margin-bottom:12px;'>Was this helpful?</p>", unsafe_allow_html=True)
                st.markdown("<div class='card-sm'>", unsafe_allow_html=True)
                fb1, fb2 = st.columns(2)
                with fb1:
                    st.button("👍  Yes, thanks!", key="fb_yes", use_container_width=True)
                with fb2:
                    st.button("👎  Not quite", key="fb_no", use_container_width=True)
                st.markdown(f"""
                <div style="margin-top:14px;">
                    <span class="score-pill">⚡ Answered instantly</span>
                    <span class="score-pill">🎫 {ticket_ref}</span>
                </div>
                """, unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)

                st.markdown("""
                <div class="infobox" style="margin-top:16px;">
                    💡 Not satisfied with this answer? Click <strong>Ask Another Question</strong> below to submit a new ticket and our team will personally review it.
                </div>
                """, unsafe_allow_html=True)

        else:
            # ── ESCALATED TO HUMAN ────────────────────────────────────────────
            left, right = st.columns([3, 2], gap="large")

            with left:
                st.markdown(f"""
                <div class="escalated-card">
                    <div class="escalated-icon">🎫</div>
                    <div class="escalated-title">Your ticket has been submitted</div>
                    <div class="escalated-sub">
                        Our support team has been notified and will personally review your question.<br><br>
                        <strong>Expected response time: within 1 business day</strong><br><br>
                        You'll receive an email confirmation at the address you provided.
                    </div>
                    <div class="ticket-ref">Ticket ID: {ticket_ref}</div>
                </div>
                """, unsafe_allow_html=True)

                st.markdown("""
                <div class="infobox" style="margin-top:16px;">
                    📧 Keep your <strong>Ticket ID</strong> handy — our team will reference it in their reply. For urgent issues, reply directly to the confirmation email.
                </div>
                """, unsafe_allow_html=True)

            with right:
                st.markdown("<div class='card-sm'>", unsafe_allow_html=True)
                st.markdown("<p style='font-size:13px;font-weight:700;color:#374151;margin-bottom:16px;'>What happens next?</p>", unsafe_allow_html=True)
                steps = [
                    ("🔔", "Ticket received", "Your request has been logged and our team notified"),
                    ("👤", "Agent assigned", "A specialist will be assigned to your case"),
                    ("🔍", "Under review", "Your question is being personally reviewed"),
                    ("📧", "Response sent", "You'll get a reply within 1 business day"),
                ]
                for icon, title, desc in steps:
                    st.markdown(f"""
                    <div style="display:flex;gap:12px;margin-bottom:16px;align-items:flex-start;">
                        <div style="width:36px;height:36px;background:#EEF2FF;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:16px;flex-shrink:0;">{icon}</div>
                        <div>
                            <p style="font-size:13px;font-weight:600;color:#111827;margin:0 0 2px;">{title}</p>
                            <p style="font-size:12px;color:#6B7280;margin:0;">{desc}</p>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("← Ask Another Question"):
            st.session_state.last_result = None
            st.rerun()

    else:
        # ── TICKET SUBMISSION FORM ────────────────────────────────────────────
        left, right = st.columns([3, 2], gap="large")

        with left:
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown("""
            <p style='font-size:20px;font-weight:700;color:#111827;margin-bottom:4px;'>How can we help you?</p>
            <p style='font-size:14px;color:#6B7280;margin-bottom:24px;'>Our AI support agent responds instantly. Complex questions are escalated to a human specialist.</p>
            """, unsafe_allow_html=True)

            name = st.text_input("Your name", placeholder="Jane Smith")
            email = st.text_input("Email address", placeholder="jane@company.com")

            category = st.selectbox("Category", [
                "Billing & Payments",
                "Account & Settings",
                "Technical Issue",
                "Features & How-to",
                "Integrations",
                "Other"
            ])

            question = st.text_area(
                "Describe your issue",
                placeholder="e.g. How do I invite team members to my workspace?",
                height=130
            )

            submit = st.button("Submit Ticket →")
            st.markdown("</div>", unsafe_allow_html=True)

            if submit:
                if not question.strip():
                    st.error("Please describe your issue before submitting.")
                else:
                    st.session_state.ticket_counter += 1
                    ticket_id = f"T{st.session_state.ticket_counter:04d}"

                    full_question = f"[{category}] {question.strip()}"

                    with st.spinner("🤖 AI agent is reviewing your question..."):
                        result = call_ask(full_question, ticket_id)

                    if "error" in result:
                        st.error(f"Could not reach the support agent API. Make sure FastAPI is running on {API_BASE}")
                    else:
                        result["ticket_id"] = ticket_id
                        st.session_state.last_result = result
                        st.session_state.history.append({
                            "ticket_id": ticket_id,
                            "question": question.strip(),
                            "category": category,
                            "escalated": result.get("escalated", False),
                            "confidence": result.get("confidence", 0),
                            "timestamp": datetime.utcnow().strftime("%H:%M")
                        })
                        st.rerun()

        with right:
            # Recent tickets this session
            if st.session_state.history:
                st.markdown("<p style='font-size:13px;font-weight:600;color:#374151;margin-bottom:10px;'>Recent tickets this session</p>", unsafe_allow_html=True)
                st.markdown("<div class='card-sm'>", unsafe_allow_html=True)
                for h in reversed(st.session_state.history[-5:]):
                    dot_color = "#059669" if not h["escalated"] else "#D97706"
                    badge_cls = "tbadge-green" if not h["escalated"] else "tbadge-amber"
                    badge_txt = "Resolved" if not h["escalated"] else "Pending"
                    st.markdown(f"""
                    <div class="trow">
                        <div class="tstatus" style="background:{dot_color};"></div>
                        <div class="tq">{h['question'][:55]}{'...' if len(h['question'])>55 else ''}</div>
                        <div class="ttime">{h['timestamp']}</div>
                        <span class="tbadge {badge_cls}">{badge_txt}</span>
                    </div>
                    """, unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
            else:
                st.markdown("<div class='card-sm'>", unsafe_allow_html=True)
                st.markdown("""
                <p style='font-size:13px;font-weight:600;color:#374151;margin-bottom:12px;'>What our AI can help with</p>
                """, unsafe_allow_html=True)
                topics = [
                    ("💳", "Billing & Subscription"),
                    ("👥", "Team & Permissions"),
                    ("🔗", "Integrations"),
                    ("🔒", "Security & SSO"),
                    ("📦", "Features & Limits"),
                    ("🛠️", "Troubleshooting"),
                ]
                for icon, topic in topics:
                    st.markdown(f"""
                    <div style="display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid #F3F4F6;">
                        <span style="font-size:16px;">{icon}</span>
                        <span style="font-size:13px;color:#374151;font-weight:500;">{topic}</span>
                    </div>
                    """, unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)

            st.markdown("""
            <div class="infobox" style="margin-top:12px;">
                ⚡ Most questions are answered instantly by our AI.<br>
                Complex or sensitive issues are automatically escalated to a human specialist and resolved within <strong>1 business day</strong>.
            </div>
            """, unsafe_allow_html=True)


# ════════════════════════════════════════════════════════
# PAGE 2a — ADMIN LOGIN GATE
# ════════════════════════════════════════════════════════
elif st.session_state.page == "admin_gate":

    st.markdown("""
    <div class="admin-login-card">
        <div class="admin-login-icon">🔒</div>
        <p style="font-size:18px;font-weight:800;color:#111827;margin-bottom:6px;">Staff access</p>
        <p style="font-size:13px;color:#6B7280;margin-bottom:24px;">This dashboard is for internal use only. Enter the admin password to continue.</p>
    </div>
    """, unsafe_allow_html=True)

    col_l, col_mid, col_r = st.columns([1, 1, 1])
    with col_mid:
        pwd = st.text_input("Password", type="password", placeholder="Admin password", label_visibility="collapsed")
        if st.button("Enter Dashboard →", use_container_width=True):
            if pwd == ADMIN_PASSWORD:
                st.session_state.admin_authenticated = True
                st.session_state.page = "dashboard"
                st.rerun()
            else:
                st.error("Incorrect password.")
        if st.button("← Back to Support", use_container_width=True):
            st.session_state.page = "support"
            st.rerun()

# ════════════════════════════════════════════════════════
# PAGE 2b — AGENT OPERATIONS DASHBOARD (admin only)
# ════════════════════════════════════════════════════════
elif st.session_state.page == "dashboard" and not st.session_state.admin_authenticated:
    st.session_state.page = "admin_gate"
    st.rerun()

elif st.session_state.page == "dashboard":

    st.markdown("""
    <div class="adminbar">
        <div class="adminbar-left">
            <span class="adminbar-badge">ADMIN</span>
            <div>
                <div class="adminbar-title">Support Operations</div>
                <div class="adminbar-sub">Live metrics from the AI support agent · staff only</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col_back, col_spacer, col_refresh, col_logout = st.columns([1.4, 4.2, 1, 1])
    with col_back:
        if st.button("← Back to Support"):
            st.session_state.page = "support"
            st.rerun()
    with col_refresh:
        if st.button("🔄 Refresh"):
            st.rerun()
    with col_logout:
        if st.button("Log out"):
            st.session_state.admin_authenticated = False
            st.session_state.page = "support"
            st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)

    dash = fetch_dashboard()

    if not dash or "tickets" not in dash:
        st.markdown("""
        <div style='text-align:center;padding:80px;background:#fff;border-radius:16px;border:1px solid #E5E7EB;'>
            <p style='font-size:48px;'>📭</p>
            <p style='font-size:16px;font-weight:600;color:#374151;margin-top:12px;'>No tickets yet</p>
            <p style='font-size:13px;color:#9CA3AF;'>Submit a support ticket to see live metrics here</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        t = dash["tickets"]
        e = dash["evaluation"]
        o = dash["observability"]

        # ── KPI row ───────────────────────────────────────────────────────────
        c1, c2, c3, c4, c5 = st.columns(5)
        kpis = [
            (c1, str(t.get("total", 0)), "Total Tickets", "", ""),
            (c2, f"{t.get('resolution_rate_pct', 0)}%", "AI Resolved", "green", f"↑ {t.get('auto_resolved',0)} tickets handled instantly"),
            (c3, f"{o.get('avg_latency_sec', 0)}s", "Avg Response", "blue", "Per AI resolution"),
            (c4, f"${o.get('total_cost_usd', 0):.3f}", "API Cost", "amber", f"{o.get('total_tokens',0):,} tokens used"),
            (c5, f"{e.get('hallucination_rate_pct', 0)}%", "Hallucination Rate", "green" if e.get('hallucination_rate_pct',0) < 5 else "red", "Lower is better"),
        ]
        for col, val, label, color_cls, sub in kpis:
            with col:
                sub_html = f"<p class='stat-sub {color_cls}'>{sub}</p>" if sub else ""
                st.markdown(f"""
                <div class="card-sm stat">
                    <p class="stat-val">{val}</p>
                    <p class="stat-label">{label}</p>
                    {sub_html}
                </div>
                """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # ── Middle row ────────────────────────────────────────────────────────
        left, mid, right = st.columns([2, 2, 3], gap="large")

        with left:
            st.markdown("<div class='card-sm'>", unsafe_allow_html=True)
            st.markdown("<p style='font-size:13px;font-weight:700;color:#111827;margin-bottom:16px;'>Resolution Breakdown</p>", unsafe_allow_html=True)
            total = max(t.get("total", 1), 1)
            auto = t.get("auto_resolved", 0)
            esc = t.get("escalated", 0)
            pbar("AI Auto-Resolved", auto / total, "#059669")
            pbar("Escalated to Human", esc / total, "#D97706")
            st.markdown(f"""
            <div style='display:flex;gap:10px;margin-top:14px;'>
                <div style='flex:1;background:#F0FDF4;border-radius:8px;padding:12px;text-align:center;'>
                    <p style='font-size:22px;font-weight:800;color:#065F46;margin:0;'>{auto}</p>
                    <p style='font-size:11px;color:#059669;margin:4px 0 0;font-weight:600;'>RESOLVED</p>
                </div>
                <div style='flex:1;background:#FFFBEB;border-radius:8px;padding:12px;text-align:center;'>
                    <p style='font-size:22px;font-weight:800;color:#92400E;margin:0;'>{esc}</p>
                    <p style='font-size:11px;color:#D97706;margin:4px 0 0;font-weight:600;'>ESCALATED</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        with mid:
            st.markdown("<div class='card-sm'>", unsafe_allow_html=True)
            st.markdown("<p style='font-size:13px;font-weight:700;color:#111827;margin-bottom:16px;'>Evaluation Scores</p>", unsafe_allow_html=True)
            pbar("Answer Accuracy", e.get("avg_hallucination_score", 0), "#059669")
            pbar("Answer Quality", e.get("avg_quality_score", 0), "#2563EB")
            st.markdown(f"""
            <div class="infobox" style="margin-top:14px;font-size:12px;">
                <strong>{e.get('total_evaluated',0)}</strong> tickets evaluated by the AI quality checker.<br>
                Answers below quality threshold are automatically escalated.
            </div>
            """, unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        with right:
            st.markdown("<div class='card-sm'>", unsafe_allow_html=True)
            st.markdown("<p style='font-size:13px;font-weight:700;color:#111827;margin-bottom:16px;'>Recent Tickets</p>", unsafe_allow_html=True)
            recent = dash.get("recent_tickets", [])
            if recent:
                for tk in recent[:6]:
                    esc = tk.get("escalated", False)
                    dot = "#059669" if not esc else "#D97706"
                    badge_cls = "tbadge-green" if not esc else "tbadge-amber"
                    badge_txt = "Resolved" if not esc else "Escalated"
                    conf = tk.get("confidence", 0)
                    ts = tk.get("timestamp", "")[:16].replace("T", " ")
                    q = tk.get("question", "")[:60] + ("..." if len(tk.get("question","")) > 60 else "")
                    st.markdown(f"""
                    <div class="trow">
                        <div class="tstatus" style="background:{dot};"></div>
                        <div style="flex:1;">
                            <p class="tq" style="margin:0 0 2px;">{q}</p>
                            <p style="font-size:11px;color:#9CA3AF;margin:0;">{ts} · {int(conf*100)}% confidence</p>
                        </div>
                        <span class="tbadge {badge_cls}">{badge_txt}</span>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.markdown("<p style='font-size:13px;color:#9CA3AF;'>No tickets yet</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
