// API_BASE is either:
//   - Docker: injected as window.__APP_CONFIG__.API_BASE = "/api" by docker-entrypoint.sh
//   - Local dev: VITE_API_BASE="/api" from .env, proxied to :8000 by vite
const API_BASE = (window.__APP_CONFIG__ && window.__APP_CONFIG__.API_BASE)
  || import.meta.env.VITE_API_BASE
  || '/api'

export async function callAsk(question, ticketId, email = '', name = '') {
  try {
    const res = await fetch(`${API_BASE}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ticket_id: ticketId,
        question,
        requester_email: email,
        requester_name: name
      })
    })
    if (!res.ok) throw new Error(`Server responded ${res.status}`)
    return await res.json()
  } catch (e) {
    return { error: e.message }
  }
}

export async function fetchDashboard() {
  try {
    const res = await fetch(`${API_BASE}/dashboard/full`)
    if (!res.ok) return {}
    return await res.json()
  } catch (e) {
    return {}
  }
}

export async function fetchEscalated() {
  try {
    const res = await fetch(`${API_BASE}/tickets/escalated`)
    if (!res.ok) return { tickets: [] }
    return await res.json()
  } catch (e) {
    return { tickets: [] }
  }
}

export async function fetchTicketsByEmail(email) {
  try {
    const res = await fetch(`${API_BASE}/tickets/by-email/${encodeURIComponent(email)}`)
    if (!res.ok) return { tickets: [] }
    return await res.json()
  } catch (e) {
    return { tickets: [] }
  }
}

export async function sendHumanReply(ticketId, reply, agentName, zendeskTicketId = '') {
  try {
    const res = await fetch(`${API_BASE}/tickets/human-reply`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ticket_id: ticketId,
        reply,
        agent_name: agentName,
        zendesk_ticket_id: zendeskTicketId
      })
    })
    if (!res.ok) throw new Error(`Server responded ${res.status}`)
    return await res.json()
  } catch (e) {
    return { error: e.message }
  }
}

export function connectDashboardSocket(onEvent) {
  // Build WebSocket URL from API_BASE:
  //   /api  → ws://localhost:5173/api/dashboard/ws  (Vite proxies it)
  //   http://x:8000 → ws://x:8000/dashboard/ws
  let wsBase
  if (API_BASE.startsWith('/')) {
    // Relative path — use current page's host
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    wsBase = `${proto}//${window.location.host}${API_BASE}`
  } else {
    wsBase = API_BASE.replace(/^http/, 'ws')
  }

  const wsUrl = `${wsBase}/dashboard/ws`
  let socket
  let closedByCaller = false

  function connect() {
    socket = new WebSocket(wsUrl)
    socket.onmessage = (msg) => {
      try { onEvent(JSON.parse(msg.data)) } catch (e) { /* ignore */ }
    }
    socket.onclose = () => {
      if (!closedByCaller) setTimeout(connect, 3000)
    }
    socket.onerror = () => socket.close()
  }

  connect()
  return () => { closedByCaller = true; socket.close() }
}

export { API_BASE }
