import { useEffect, useState } from 'react'
import { connectDashboardSocket, fetchDashboard, fetchEscalated, sendHumanReply } from '../api'
import ProgressBar from './ProgressBar'

const TAB_ICONS = { overview: '◧', queue: '◔', log: '≣' }
const LOG_COLORS = { success: '#1F6F5C', error: '#B4472E', warn: '#B8763E', info: '#9A968A' }

export default function AdminDashboard({ onLogout, onBack }) {
  const [dash, setDash]           = useState(null)
  const [escalated, setEscalated] = useState([])
  const [loading, setLoading]     = useState(true)
  const [activeTab, setActiveTab] = useState('overview')
  const [selected, setSelected]   = useState(null)
  const [reply, setReply]         = useState('')
  const [agentName, setAgentName] = useState('Support Agent')
  const [sending, setSending]     = useState(false)
  const [log, setLog]             = useState([])

  const addLog = (msg, type = 'info') =>
    setLog(prev => [...prev, { message: msg, type, time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }) }])

  const load = async (silent = false) => {
    if (!silent) setLoading(true)
    const [d, e] = await Promise.all([fetchDashboard(), fetchEscalated()])
    setDash(d)
    setEscalated(e.tickets || [])
    setLoading(false)
    if (!silent) addLog('Dashboard refreshed', 'info')
  }

  useEffect(() => { load() }, [])

  useEffect(() => {
    const dc = connectDashboardSocket((event) => {
      const msgs = {
        ticket_escalated:         `Ticket ${event.ticket_id} escalated — ${event.reason}`,
        ticket_auto_resolved:     `Ticket ${event.ticket_id} auto-resolved (${Math.round((event.confidence||0)*100)}% confidence)`,
        ticket_resolved_by_human: `Ticket ${event.ticket_id} resolved by ${event.resolved_by || 'a human'}`,
      }
      const types = { ticket_escalated: 'warn', ticket_auto_resolved: 'success', ticket_resolved_by_human: 'success' }
      if (msgs[event.type]) addLog(msgs[event.type], types[event.type] || 'info')

      // Update escalated ticket in-place if resolved (Human Queue tab)
      if (event.type === 'ticket_resolved_by_human') {
        setEscalated(prev => prev.map(t =>
          String(t.ticket_id) === String(event.ticket_id)
            ? { ...t, status: 'resolved', human_reply: event.answer, resolved_by: event.resolved_by }
            : t
        ))

        // Also patch the Overview tab's "Recent Tickets" widget the same
        // way — it reads from a separate table (`dash.recent_tickets`) that
        // isn't touched by the update above. Previously this only got
        // refreshed by the load(true) call below, but that's a plain
        // refetch racing against a fire-and-forget background DB write on
        // the server, so it could still show "Pending" for a moment (or
        // longer under load) even though the reply had already gone out.
        // Patching it directly from the event itself removes that race.
        setDash(prev => {
          if (!prev?.recent_tickets) return prev
          return {
            ...prev,
            recent_tickets: prev.recent_tickets.map(t =>
              String(t.ticket_id) === String(event.ticket_id)
                ? { ...t, status: 'resolved_by_human' }
                : t
            )
          }
        })
      }
      load(true)
    })
    return dc
  }, [])

  const pendingCount = escalated.filter(t => t.status === 'pending_human').length

  const handleSend = async (ticket) => {
    if (!reply.trim()) return
    setSending(true)
    const result = await sendHumanReply(ticket.ticket_id, reply, agentName, ticket.zendesk_ticket_id || '')
    setSending(false)
    if (result.error) { addLog(`Failed to send reply: ${result.error}`, 'error'); return }
    addLog(`Reply sent to ${ticket.ticket_id} by ${agentName}`, 'success')
    setEscalated(prev => prev.map(t =>
      t.ticket_id === ticket.ticket_id
        ? { ...t, status: 'resolved', human_reply: reply, resolved_by: agentName }
        : t
    ))
    setReply('')
    setSelected(null)
  }

  const TABS = [
    { id: 'overview', label: 'Overview' },
    { id: 'queue',    label: 'Human Queue', count: pendingCount || null },
    { id: 'log',      label: 'Activity Log', count: log.length || null },
  ]

  return (
    <div className="admin-shell">
      {/* ── Admin bar ─────────────────────────────────────────── */}
      <div className="adminbar">
       <div className="adminbar-left">
  <div className="admin-icon">
    🛡️
  </div>

  <div>
    <div className="adminbar-title">
      Support Operations
      <span className="adminbar-badge">ADMIN</span>
    </div>

    <div className="adminbar-sub">
      Live dashboard · Staff only
    </div>
  </div>
</div>
       <div className="adminbar-actions">
  <button className="btn ghost" onClick={onBack}>
    ← Home
  </button>

  <button className="btn secondary small" onClick={load}>
    ↻ Refresh
  </button>

  <button className="btn danger-outline small" onClick={onLogout}>
    Log out
  </button>
</div>
      </div>

      {/* ── Tabs ──────────────────────────────────────────────── */}
      <div className="tabstrip">
        {TABS.map(tab => (
          <button key={tab.id} className={activeTab === tab.id ? 'active' : ''} onClick={() => setActiveTab(tab.id)}>
            <span>{TAB_ICONS[tab.id]}</span>
            {tab.label}
            {!!tab.count && <span className="tab-count">{tab.count}</span>}
          </button>
        ))}
      </div>

      {loading && <p className="spinner-text">Loading…</p>}

      {/* ── Overview ──────────────────────────────────────────── */}
      {!loading && activeTab === 'overview' && (
        !dash?.tickets ? (
          <EmptyState title="No tickets yet" sub="Submit a support ticket to see live metrics here" />
        ) : (
          <>
            <KpiRow dash={dash} />
            <div style={{ height: 20 }} />
            <div className="dash-grid">
              <ResolutionBreakdown t={dash.tickets} />
              <EvaluationScores e={dash.evaluation} />
              <RecentTickets tickets={dash.recent_tickets || []} />
            </div>
          </>
        )
      )}

      {/* ── Human Queue ───────────────────────────────────────── */}
      {!loading && activeTab === 'queue' && (
        escalated.length === 0 ? (
          <EmptyState title="No escalated tickets" sub="All tickets have been handled by the AI agent" icon="✅" />
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: selected ? '1fr 1fr' : '1fr', gap: 24, alignItems: 'start' }}>
            {/* List */}
            <div>
              <p className="section-title" style={{ marginBottom: 14 }}>
                {pendingCount} pending · {escalated.length - pendingCount} resolved
              </p>
              {escalated.map((ticket, i) => (
                <TicketQueueItem
                  key={i}
                  ticket={ticket}
                  isSelected={selected?.ticket_id === ticket.ticket_id}
                  onClick={() => {
                    if (ticket.status === 'pending_human') {
                      setSelected(ticket); setReply('')
                    }
                  }}
                />
              ))}
            </div>

            {/* Reply panel */}
            {selected && (
              <div style={{ position: 'sticky', top: 20 }}>
                <ReplyPanel
                  ticket={selected}
                  reply={reply}
                  setReply={setReply}
                  agentName={agentName}
                  setAgentName={setAgentName}
                  sending={sending}
                  onSend={() => handleSend(selected)}
                  onClose={() => setSelected(null)}
                />
              </div>
            )}
          </div>
        )
      )}

      {/* ── Activity Log ──────────────────────────────────────── */}
      {!loading && activeTab === 'log' && (
        <div className="card-sm">
          <p className="section-title">Session activity</p>
          {log.length === 0
            ? <p style={{ fontSize: 13, color: '#9A968A' }}>No activity recorded yet.</p>
            : [...log].reverse().map((entry, i) => (
              <div className="log-entry" key={i}>
                <div className="log-dot" style={{ background: LOG_COLORS[entry.type] || '#9A968A' }} />
                <div>
                  <p className="log-msg">{entry.message}</p>
                  <p className="log-time">{entry.time}</p>
                </div>
              </div>
            ))
          }
        </div>
      )}
    </div>
  )
}

// ── Ticket queue item ──────────────────────────────────────────────────────────
function TicketQueueItem({ ticket, isSelected, onClick }) {
  const isPending  = ticket.status === 'pending_human'
  const isResolved = !isPending

  return (
    <div
      onClick={onClick}
      className="queue-item"
      style={{
        borderColor: isSelected ? '#1F6F5C' : isPending ? '#EEDCB4' : '#E6EFE8',
        background:  isSelected ? '#F0F7F4'  : isPending ? '#fff'    : '#FAFCFA',
        cursor: isPending ? 'pointer' : 'default',
        marginBottom: 12
      }}
    >
      {/* Header */}
      <div className="queue-item-head" style={{ marginBottom: 10 }}>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
          <span className={`tbadge ${isPending ? 'tbadge-amber' : 'tbadge-green'}`}>
            {isPending ? '⏳ Pending' : '✓ Resolved'}
          </span>
          <span className="queue-meta mono">#{ticket.ticket_id}</span>
          {ticket.zendesk_ticket_id && ticket.zendesk_ticket_id !== ticket.ticket_id && (
            <span className="queue-meta">· ZD #{ticket.zendesk_ticket_id}</span>
          )}
        </div>
        <span className="queue-meta">{(ticket.timestamp || '').slice(0,16).replace('T',' ')}</span>
      </div>

      {/* Customer question */}
      <p className="queue-q">{ticket.question}</p>
      {ticket.requester_email && (
        <p className="queue-meta" style={{ marginBottom: 10 }}>📧 {ticket.requester_email}</p>
      )}

      {/* Escalation reason badge */}
      {ticket.reason && (
        <div style={{ marginBottom: 10 }}>
          <span style={{ fontSize: 11, background: '#FEF3C7', color: '#92400E', padding: '3px 10px', borderRadius: 20, fontWeight: 600 }}>
            {ticket.reason}
          </span>
        </div>
      )}

      {/* AI draft */}
      <div className="queue-draft">
        <p style={{ fontSize: 10.5, fontWeight: 700, color: '#9A968A', margin: '0 0 6px', textTransform: 'uppercase', letterSpacing: '.05em' }}>AI Draft</p>
        <p style={{ margin: 0, fontSize: 13, color: '#4B4A42', lineHeight: 1.6 }}>
          {(ticket.answer || '').slice(0, 200)}{(ticket.answer || '').length > 200 ? '…' : ''}
        </p>
      </div>

      {/* Human reply (if resolved) */}
      {ticket.human_reply && (
        <div style={{ marginTop: 12, background: '#F0F7F4', border: '1px solid #C9E4DA', borderRadius: 10, padding: '14px 16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
            <div style={{ width: 30, height: 30, borderRadius: '50%', background: '#1F6F5C', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14, flexShrink: 0 }}>👤</div>
            <div>
              <p style={{ fontSize: 13, fontWeight: 700, color: '#14342C', margin: 0 }}>{ticket.resolved_by || 'Support Agent'}</p>
              <p style={{ fontSize: 11, color: '#3D6E60', margin: 0 }}>{ticket.resolved_at ? new Date(ticket.resolved_at).toLocaleString('en-US',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}) : 'Replied'}</p>
            </div>
            <span style={{ marginLeft: 'auto', fontSize: 11, background: '#DCEEE6', color: '#14342C', padding: '2px 8px', borderRadius: 20, fontWeight: 700 }}>Sent to customer</span>
          </div>
          <p style={{ fontSize: 13.5, color: '#1B4332', lineHeight: 1.7, margin: 0, whiteSpace: 'pre-wrap', borderTop: '1px solid #BBF7D0', paddingTop: 10 }}>
            {ticket.human_reply}
          </p>
        </div>
      )}

      {isPending && (
        <p style={{ fontSize: 12, color: '#1F6F5C', fontWeight: 700, margin: '10px 0 0' }}>→ Click to reply</p>
      )}
    </div>
  )
}

// ── Reply panel ────────────────────────────────────────────────────────────────
function ReplyPanel({ ticket, reply, setReply, agentName, setAgentName, sending, onSend, onClose }) {
  return (
    <div className="card" style={{ border: '1.5px solid #1F6F5C' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <p className="serif" style={{ fontSize: 17, fontWeight: 600, color: '#14141A', margin: 0 }}>Reply to customer</p>
        <button onClick={onClose} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 20, color: '#B8B4A6', lineHeight: 1 }}>×</button>
      </div>

      {/* Question */}
      <div style={{ background: '#FBFAF6', border: '1px solid #EAE6D9', borderRadius: 10, padding: '14px 16px', marginBottom: 16 }}>
        <p style={{ fontSize: 10.5, fontWeight: 700, color: '#9A968A', margin: '0 0 6px', textTransform: 'uppercase', letterSpacing: '.05em' }}>Customer question</p>
        <p style={{ fontSize: 13.5, color: '#33322B', margin: 0, lineHeight: 1.6 }}>{ticket.question}</p>
        {ticket.requester_email && <p style={{ fontSize: 11.5, color: '#9A968A', margin: '6px 0 0' }}>From: {ticket.requester_email}</p>}
      </div>

      {/* Load draft button */}
      <button
        className="btn secondary small"
        style={{ marginBottom: 14 }}
        onClick={() => setReply(ticket.answer || '')}
      >
        📋 Load AI draft as starting point
      </button>

      {/* Reply textarea */}
      <div className="field">
        <label className="field-label">Your reply to the customer</label>
        <textarea
          value={reply}
          onChange={e => setReply(e.target.value)}
          placeholder="Type your reply here…"
          rows={7}
          style={{ minHeight: 140 }}
        />
      </div>

      {/* Agent name */}
      <div className="field">
        <label className="field-label">Your name (shown to customer)</label>
        <input value={agentName} onChange={e => setAgentName(e.target.value)} />
      </div>

      {/* Send */}
      <div style={{ display: 'flex', gap: 10 }}>
        <button
          className="btn"
          style={{ flex: 1, background: reply.trim() && !sending ? '#1F6F5C' : '#D1D0CA' }}
          disabled={!reply.trim() || sending}
          onClick={onSend}
        >
          {sending ? 'Sending…' : '✓ Send reply to customer'}
        </button>
        <button className="btn secondary" style={{ width: 'auto', padding: '13px 20px' }} onClick={onClose}>
          Cancel
        </button>
      </div>

      <div className="infobox" style={{ marginTop: 16, fontSize: 12.5 }}>
        Sending posts your reply to the customer's Zendesk ticket, marks it solved, and notifies Slack.
      </div>
    </div>
  )
}

// ── Sub-components ─────────────────────────────────────────────────────────────
function EmptyState({ title, sub, icon = '📭' }) {
  return (
    <div className="empty-state">
      <p className="icon">{icon}</p>
      <p className="title">{title}</p>
      <p className="sub">{sub}</p>
    </div>
  )
}

function KpiRow({ dash }) {
  const t = dash.tickets, e = dash.evaluation, o = dash.observability
  const hallRate = e?.hallucination_rate_pct || 0
  const pending  = t?.pending_human || 0
  return (
    <div className="kpi-grid">
      {[
        [String(t?.total || 0), 'Total Tickets', '', ''],
        [`${t?.resolution_rate_pct || 0}%`, 'AI Resolved', 'green', `${t?.auto_resolved || 0} handled instantly`],
        [`${pending}`, 'Awaiting Human', pending > 0 ? 'amber' : 'green', pending > 0 ? 'Needs attention' : 'All clear'],
        [`${o?.avg_latency_sec || 0}s`, 'Avg Response', 'blue', 'Per AI resolution'],
        [`${hallRate}%`, 'Hallucination Rate', hallRate < 5 ? 'green' : 'red', 'Lower is better'],
      ].map(([val, label, cls, sub], i) => (
        <div className="card-sm stat" key={i}>
          <p className="stat-val">{val}</p>
          <p className="stat-label">{label}</p>
          {sub && <p className={`stat-sub ${cls}`}>{sub}</p>}
        </div>
      ))}
    </div>
  )
}

function ResolutionBreakdown({ t }) {
  const total = Math.max(t?.total || 1, 1)
  const auto = t?.auto_resolved || 0, esc = t?.escalated || 0
  return (
    <div className="card-sm">
      <p className="section-title">Resolution breakdown</p>
      <ProgressBar label="AI auto-resolved" value={auto/total} color="#1F6F5C" />
      <ProgressBar label="Escalated to human" value={esc/total} color="#B8763E" />
      <div className="resbox-row">
        <div className="resbox" style={{ background: '#F0F7F4' }}>
          <p className="resbox-val" style={{ color: '#14342C' }}>{auto}</p>
          <p className="resbox-label" style={{ color: '#1F6F5C' }}>RESOLVED</p>
        </div>
        <div className="resbox" style={{ background: '#FBF5EB' }}>
          <p className="resbox-val" style={{ color: '#5C3E17' }}>{esc}</p>
          <p className="resbox-label" style={{ color: '#B8763E' }}>ESCALATED</p>
        </div>
      </div>
    </div>
  )
}

function EvaluationScores({ e }) {
  return (
    <div className="card-sm">
      <p className="section-title">Evaluation scores</p>
      <ProgressBar label="Answer accuracy" value={e?.avg_hallucination_score || 0} color="#1F6F5C" />
      <ProgressBar label="Answer quality"  value={e?.avg_quality_score || 0}      color="#2A5DA8" />
      <div className="infobox" style={{ marginTop: 14, fontSize: 12 }}>
        <strong>{e?.total_evaluated || 0}</strong> tickets evaluated by the AI quality checker.
      </div>
    </div>
  )
}

function RecentTickets({ tickets }) {
  return (
    <div className="card-sm">
      <p className="section-title">Recent tickets</p>
      {tickets.length === 0 && <p style={{ fontSize: 13, color: '#9A968A' }}>No tickets yet</p>}
      {tickets.slice(0,6).map((tk, i) => {
        const esc = tk.escalated, conf = tk.confidence || 0
        const ts  = (tk.timestamp||'').slice(0,16).replace('T',' ')
        const q   = (tk.question||'').slice(0,60) + ((tk.question||'').length > 60 ? '…' : '')
        const st  = tk.status || (esc ? 'escalated' : 'resolved')
        const pending = st === 'pending_human' || (esc && st !== 'resolved_by_human' && st !== 'resolved')
        return (
          <div className="trow" key={i}>
            <div className="tstatus" style={{ background: pending ? '#B8763E' : '#1F6F5C' }} />
            <div style={{ flex: 1 }}>
              <p className="tq">{q}</p>
              <p style={{ fontSize: 11, color: '#B8B4A6', margin: 0 }}>{ts} · {Math.round(conf*100)}% confidence</p>
            </div>
            <span className={`tbadge ${pending ? 'tbadge-amber' : 'tbadge-green'}`}>
              {pending ? 'Pending' : st === 'resolved_by_human' ? 'Human' : 'Resolved'}
            </span>
          </div>
        )
      })}
    </div>
  )
}
