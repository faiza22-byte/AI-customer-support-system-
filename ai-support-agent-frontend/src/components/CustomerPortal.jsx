import { useEffect, useState } from 'react'
import ResultCard from './ResultCard'
import TicketForm from './TicketForm'

export default function CustomerPortal({ customer, tickets, submitting, onSubmit, onLogout }) {
  const [view, setView]         = useState('home')
  const [selectedId, setSelectedId] = useState(null)   // store ID, not the object
  const [lastResult, setLastResult] = useState(null)
  const [apiError, setApiError]     = useState('')
  const [newReplyId, setNewReplyId] = useState(null)    // tracks which ticket just got a reply

  // Derive selected ticket LIVE from tickets array — never stale
  const selectedTicket = tickets.find(t => t.ticket_id === selectedId) || null

  // The page shown right after submitting claims "This page updates
  // automatically... no need to refresh" — but it was rendering a frozen
  // one-time snapshot (`lastResult`) instead of the live `tickets` array,
  // so a reply arriving while the customer was still on this page never
  // showed up until they navigated away and back. Re-deriving it from the
  // live `tickets` array (same pattern as selectedTicket above) fixes that.
  const liveResult = lastResult
    ? (tickets.find(t => t.ticket_id === lastResult.ticket_id) || lastResult)
    : null

  // Detect when a pending ticket gets a human reply and customer is on that detail page
  useEffect(() => {
    tickets.forEach(t => {
      if (t.humanReply && t.ticket_id === selectedId) {
        // If customer is on the detail page — already showing live
        // If on home page — flash the ticket row
        setNewReplyId(t.ticket_id)
        setTimeout(() => setNewReplyId(null), 4000)
      }
    })
  }, [tickets.map(t => t.humanReply).join(',')])

  const handleSubmit = async (form) => {
    setApiError('')
    const result = await onSubmit(form)
    if (result?.error) { setApiError('Could not reach the support API. Make sure the backend is running.'); return }
    setLastResult(result)
    setView('result')
  }

  const openTicket = (ticket) => {
    setSelectedId(ticket.ticket_id)
    setView('ticket-detail')
  }

  return (
    <div className="portal-shell">
      {/* ── Nav ──────────────────────────────────────────────────────── */}
      <div className="portal-nav">
        <button className="portal-logo" onClick={() => setView('home')}>Nova<span>Desk</span></button>
        <div className="portal-nav-right">
          <span className="portal-greeting">Hi, {customer.name.split(' ')[0]}</span>
         <button
  className="btn small"
  onClick={() => {
    setView("new-ticket");
    setLastResult(null);
  }}
>
  + New Ticket
</button>

<button
  className="btn secondary small"
  onClick={onLogout}
>
  Log out
</button>
        </div>
      </div>

      {/* ── Home — ticket list ────────────────────────────────────────── */}
      {view === 'home' && (
        <div>
          <div className="portal-hero">
            <h2 className="portal-hero-title">Your Support Tickets</h2>
            <p className="portal-hero-sub">Track your requests and view responses from our team.</p>
          </div>

          {tickets.length === 0 ? (
            <div className="portal-empty">
              <div className="portal-empty-icon">💬</div>
              <p className="portal-empty-title">No tickets yet</p>
              <p className="portal-empty-sub">Submit your first support request and get an instant AI answer.</p>
              <button className="btn" style={{ width: 'auto', marginTop: 20, padding: '12px 28px' }} onClick={() => setView('new-ticket')}>Submit a ticket →</button>
            </div>
          ) : (
            <div className="ticket-list">
              {tickets.map((t) => {
                const hasNewReply = newReplyId === t.ticket_id
                const isReplied   = !!t.humanReply
                const isPending   = t.escalated && !t.humanReply
                const dotColor    = isReplied ? '#1F6F5C' : isPending ? '#B8763E' : '#1F6F5C'
                const badgeCls    = isReplied ? 'tbadge-green' : isPending ? 'tbadge-amber' : 'tbadge-green'
                const badgeTxt    = isReplied ? '✓ Replied' : isPending ? '⏳ Pending' : '✓ Resolved'

                return (
                  <div
                    key={t.ticket_id}
                    className="ticket-list-item"
                    onClick={() => openTicket(t)}
                    style={{
                      borderColor: hasNewReply ? '#1F6F5C' : undefined,
                      background: hasNewReply ? '#F0F7F4' : undefined,
                      animation: hasNewReply ? 'replyPulse 0.6s ease' : undefined,
                    }}
                  >
                    <div className="tli-left">
                      <div className="tli-dot" style={{ background: dotColor }} />
                      <div>
                        <p className="tli-question">
                          {t.question.length > 80 ? t.question.slice(0, 80) + '…' : t.question}
                        </p>
                        <p className="tli-meta">
                          {t.category} · {new Date(t.timestamp).toLocaleDateString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
                          {hasNewReply && <span style={{ color: '#1F6F5C', fontWeight: 700, marginLeft: 8 }}>· New reply!</span>}
                        </p>
                      </div>
                    </div>
                    <div className="tli-right">
                      <span className={`tbadge ${badgeCls}`}>{badgeTxt}</span>
                      <span className="tli-arrow">›</span>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}

      {/* ── New Ticket ────────────────────────────────────────────────── */}
      {view === 'new-ticket' && (
        <div>
          <button className="back-btn" onClick={() => setView('home')}>← Back to tickets</button>
          {apiError && <div className="infobox warn" style={{ marginBottom: 16 }}>{apiError}</div>}
          <TicketForm onSubmit={handleSubmit} submitting={submitting} history={[]} hideHistory />
        </div>
      )}

      {/* ── Result after submit ───────────────────────────────────────── */}
      {view === 'result' && liveResult && (
        <div>
          <button className="back-btn" onClick={() => setView('home')}>← Back to tickets</button>
          <ResultCard result={liveResult} onAskAnother={() => setView('new-ticket')} />
        </div>
      )}

      {/* ── Ticket detail — always reads from live tickets array ─────── */}
      {view === 'ticket-detail' && selectedTicket && (
        <TicketDetail
          ticket={selectedTicket}
          onBack={() => setView('home')}
        />
      )}

      {/* No ticket found (edge case) */}
      {view === 'ticket-detail' && !selectedTicket && (
        <div>
          <button className="back-btn" onClick={() => setView('home')}>← Back to tickets</button>
          <p style={{ color: '#9A968A', fontSize: 14 }}>Ticket not found.</p>
        </div>
      )}
    </div>
  )
}

// ── Ticket Detail ──────────────────────────────────────────────────────────────
// Receives the LIVE ticket object (re-renders automatically when parent updates)
function TicketDetail({ ticket, onBack }) {
  const isReplied = !!ticket.humanReply
  const isPending = ticket.escalated && !ticket.humanReply
  const isResolved = !ticket.escalated

  return (
    <div>
      <button className="back-btn" onClick={onBack}>← Back to tickets</button>
      <div className="ticket-detail-card">

        {/* Header */}
        <div className="td-header">
          <span
            className={`tbadge ${isReplied ? 'tbadge-green' : isPending ? 'tbadge-amber' : 'tbadge-green'}`}
            style={{ marginBottom: 10, display: 'inline-block' }}
          >
            {isReplied ? '✓ Replied by team' : isPending ? '⏳ Awaiting reply' : '✓ AI Resolved'}
          </span>
          <h2 className="td-title">{ticket.question}</h2>
          <p className="td-meta">
            {ticket.category} · Ticket {ticket.ticket_id} ·{' '}
            {new Date(ticket.timestamp).toLocaleString('en-US', {
              month: 'short', day: 'numeric', year: 'numeric',
              hour: '2-digit', minute: '2-digit'
            })}
          </p>
        </div>

        {/* AI-resolved answer */}
        {isResolved && (
          <div className="td-section">
            <p className="td-section-label">AI Answer</p>
            <div className="td-answer-box">{ticket.answer}</div>
            {ticket.sources && ticket.sources.length > 0 && (
              <div style={{ marginTop: 12 }}>
                {ticket.sources.map((s, i) => (
                  <span className="source-chip" key={i}>📄 {s}</span>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Escalated — show human reply OR pending state */}
        {ticket.escalated && (
          <div className="td-section">
            <p className="td-section-label">
              {isReplied ? 'Reply from Support Team' : 'Ticket Status'}
            </p>

            {isReplied ? (
              /* ── Human reply — shown live as soon as WebSocket fires ── */
              <div className="td-human-reply" style={{ animation: 'replyFadeIn .5s ease' }}>
                <div className="td-reply-header">
                  <div className="td-reply-avatar">👤</div>
                  <div>
                    <p className="td-reply-name">{ticket.resolvedBy || ticket.resolved_by || 'Support Team'}</p>
                    <p className="td-reply-label">Support Agent · Just now</p>
                  </div>
                  <span style={{
                    marginLeft: 'auto', fontSize: 11, background: '#DCEEE6',
                    color: '#14342C', padding: '2px 10px', borderRadius: 20, fontWeight: 700
                  }}>
                    ✓ Sent to you
                  </span>
                </div>
                <div className="td-reply-body">{ticket.humanReply || ticket.human_reply}</div>
              </div>
            ) : (
              /* ── Pending — auto-updates when reply arrives ── */
              <div className="td-pending-box">
                <p className="td-pending-icon">🎫</p>
                <p className="td-pending-title">Ticket submitted · awaiting reply</p>
                <p className="td-pending-sub">
                  Our team will respond within 1 business day.<br />
                  <strong>This page updates automatically</strong> when they reply — no need to refresh.
                </p>
                <div className="td-ticket-ref">{ticket.ticket_id}</div>

                {/* Live indicator */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, justifyContent: 'center', marginTop: 16 }}>
                  <div style={{
                    width: 8, height: 8, borderRadius: '50%', background: '#1F6F5C',
                    animation: 'livePulse 1.5s infinite'
                  }} />
                  <span style={{ fontSize: 12, color: '#3D6E60', fontWeight: 600 }}>Listening for reply…</span>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Evaluation accordion */}
        {ticket.evaluation && <EvalAccordion ev={ticket.evaluation} conf={ticket.confidence} />}
      </div>
    </div>
  )
}

function EvalAccordion({ ev, conf }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="td-section" style={{ borderTop: '1px solid #EAE6D9', paddingTop: 16, marginTop: 8 }}>
      <button className="link-btn" style={{ fontSize: 12, color: '#9A968A' }} onClick={() => setOpen(o => !o)}>
        {open ? '▲ Hide' : '▼ Show'} AI quality report
      </button>
      {open && (
        <div className="eval-grid" style={{ marginTop: 14 }}>
          {[
            ['Hallucination safety', ev.hallucination_score],
            ['Answer quality',       ev.quality_score],
            ['Completeness',         ev.completeness],
            ['Clarity',              ev.clarity],
            ['Relevance',            ev.relevance],
            ['Confidence',           conf],
          ].map(([label, val]) => (
            <div key={label}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: '#6B6A5F', marginBottom: 4 }}>
                <span>{label}</span>
                <strong style={{ color: '#1B1B1F' }}>{Math.round((val || 0) * 100)}%</strong>
              </div>
              <div style={{ background: '#F1EEE4', borderRadius: 99, height: 6 }}>
                <div style={{
                  width: `${Math.round((val || 0) * 100)}%`, height: 6, borderRadius: 99,
                  background: (val || 0) >= 0.8 ? '#1F6F5C' : (val || 0) >= 0.6 ? '#B8763E' : '#B4472E',
                  transition: 'width .4s'
                }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
