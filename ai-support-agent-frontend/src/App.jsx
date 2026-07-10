import { useEffect, useState } from 'react'
import { callAsk, connectDashboardSocket, fetchTicketsByEmail } from './api'

import Landing        from './components/Landing'
import CustomerAuth   from './components/CustomerAuth'
import CustomerPortal from './components/CustomerPortal'
import AdminLogin     from './components/AdminLogin'
import AdminDashboard from './components/AdminDashboard'

const LS_CUSTOMER = 'nd_customer'
const LS_TICKETS  = 'nd_tickets'
const LS_ADMIN    = 'nd_admin_auth'

const ls = {
  get: (k)    => { try { return JSON.parse(localStorage.getItem(k)) } catch { return null } },
  set: (k, v) => v ? localStorage.setItem(k, JSON.stringify(v)) : localStorage.removeItem(k),
}

export default function App() {
  const [page, setPage]           = useState('landing')
  const [customer, setCustomer]   = useState(() => ls.get(LS_CUSTOMER))
  const [tickets, setTickets]     = useState([])
  const [adminAuth, setAdminAuth] = useState(() => ls.get(LS_ADMIN))
  const [submitting, setSubmitting] = useState(false)

  // Restore session
  useEffect(() => {
    if (adminAuth) { setPage('admin'); return }
    if (customer)  { setPage('customer'); loadCustomerTickets(customer.email); return }
  }, [])

  // Loads this customer's real tickets from the backend database, rather
  // than trusting the local cache — previously `tickets` was a single
  // unscoped localStorage array shared by every account created in this
  // browser, so switching between customer accounts (or a different
  // browser/device entirely) either showed the wrong tickets or none at
  // all, even though the real data was safely sitting in SQLite the whole
  // time.
  const loadCustomerTickets = async (email) => {
    if (!email) return
    const { tickets: dbTickets } = await fetchTicketsByEmail(email)
    const seen = new Set()
    const mapped = []
    for (const t of (dbTickets || [])) {
      if (seen.has(t.ticket_id)) continue   // defensive de-dupe by ticket_id
      seen.add(t.ticket_id)
      mapped.push({
        ticket_id:   t.ticket_id,
        question:    t.question,
        category:    t.category || '',
        answer:      t.answer,
        escalated:   !!t.escalated,
        confidence:  t.confidence || 0,
        sources:     t.sources || [],
        humanReply:  t.human_reply || null,
        human_reply: t.human_reply || null,
        resolvedBy:  t.resolved_by || null,
        resolved_by: t.resolved_by || null,
        status:      t.status || (t.escalated ? 'pending_human' : 'resolved'),
        timestamp:   t.timestamp || t.created_at,
      })
    }
    setTickets(mapped)
  }

  // Persist tickets
  useEffect(() => { ls.set(LS_TICKETS, tickets) }, [tickets])

  // WebSocket — listen for human replies and update ticket state live
  useEffect(() => {
    const pendingIds = tickets
      .filter(t => t.escalated && !t.humanReply && !t.human_reply)
      .map(t => String(t.ticket_id))

    if (pendingIds.length === 0) return

    const disconnect = connectDashboardSocket((event) => {
      if (
        event.type === 'ticket_resolved_by_human' &&
        pendingIds.includes(String(event.ticket_id))
      ) {
        setTickets(prev => prev.map(t =>
          String(t.ticket_id) === String(event.ticket_id)
            ? {
                ...t,
                // Normalize to both keys so TicketDetail always finds it
                humanReply:  event.answer,
                human_reply: event.answer,
                resolvedBy:  event.resolved_by,
                resolved_by: event.resolved_by,
                status: 'resolved_by_human'
              }
            : t
        ))
      }
    })
    return disconnect
  }, [tickets.filter(t => t.escalated && !t.humanReply && !t.human_reply).map(t => t.ticket_id).join(',')])

  // ── Customer auth ────────────────────────────────────────────────────────
  const handleCustomerLogin = (cust) => {
    setCustomer(cust); ls.set(LS_CUSTOMER, cust); setPage('customer')
    loadCustomerTickets(cust.email)
  }
  const handleCustomerLogout = () => {
    setCustomer(null); setTickets([]); ls.set(LS_CUSTOMER, null); ls.set(LS_TICKETS, null); setPage('landing')
  }

  // ── Admin auth ───────────────────────────────────────────────────────────
  const handleAdminLogin  = (auth) => { setAdminAuth(auth); ls.set(LS_ADMIN, auth); setPage('admin') }
  const handleAdminLogout = ()     => { setAdminAuth(null); ls.set(LS_ADMIN, null); setPage('landing') }

  // ── Ticket submission ────────────────────────────────────────────────────
  const handleSubmitTicket = async ({ category, question }) => {
    setSubmitting(true)
    // Collision-proof by construction (timestamp + random suffix) — doesn't
    // depend on any local counter, so it can never collide with a ticket_id
    // that already exists on the backend for this customer (which is what
    // happened before: a fresh browser/device always started counting from
    // the same base, so a new ticket could land on an ID the server already
    // had, silently overwriting that old ticket's row and showing up twice
    // in the UI — one copy from the backend fetch, one from the local append).
    const ticketId = `T${Date.now().toString(36).toUpperCase()}${Math.random().toString(36).slice(2, 5).toUpperCase()}`

    const result = await callAsk(
      `[${category}] ${question}`,
      ticketId,
      customer?.email || '',
      customer?.name  || ''
    )
    setSubmitting(false)
    if (result.error) return { error: result.error }

    const ticket = {
      ticket_id:   result.ticket_id || ticketId,
      question,
      category,
      answer:      result.answer,
      escalated:   !!result.escalated,
      confidence:  result.confidence || 0,
      sources:     result.sources || [],
      evaluation:  result.evaluation || null,
      humanReply:  null,
      human_reply: null,
      resolvedBy:  null,
      resolved_by: null,
      status:      result.escalated ? 'pending_human' : 'resolved',
      timestamp:   new Date().toISOString(),
    }

    setTickets(prev => [ticket, ...prev.filter(t => t.ticket_id !== ticket.ticket_id)])
    return ticket
  }

  // ── Render ───────────────────────────────────────────────────────────────
  if (page === 'landing')
    return <Landing
      onCustomerClick={() => customer ? setPage('customer') : setPage('customer-auth')}
      onAdminClick={()   => adminAuth ? setPage('admin')   : setPage('admin-login')}
    />

  if (page === 'customer-auth')
    return <CustomerAuth onLogin={handleCustomerLogin} onBack={() => setPage('landing')} />

  if (page === 'customer')
    return <CustomerPortal
      customer={customer} tickets={tickets} submitting={submitting}
      onSubmit={handleSubmitTicket} onLogout={handleCustomerLogout}
    />

  if (page === 'admin-login')
    return <AdminLogin onLogin={handleAdminLogin} onBack={() => setPage('landing')} />

  if (page === 'admin')
    return <AdminDashboard onLogout={handleAdminLogout} onBack={() => setPage('landing')} />

  return null
}
