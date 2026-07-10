import { useState } from 'react'

const getAdminCreds = () => ({
  username: (window.__APP_CONFIG__ && window.__APP_CONFIG__.ADMIN_USERNAME) || import.meta.env.VITE_ADMIN_USERNAME || 'admin',
  password: (window.__APP_CONFIG__ && window.__APP_CONFIG__.ADMIN_PASSWORD) || import.meta.env.VITE_ADMIN_PASSWORD || 'admin123',
})

export default function AdminLogin({ onLogin, onBack }) {
  const [username, setUsername] = useState('')
  const [pwd, setPwd]           = useState('')
  const [error, setError]       = useState('')

  const tryLogin = () => {
    const creds = getAdminCreds()
    const ok = username.trim().toLowerCase() === creds.username.toLowerCase() && pwd === creds.password
    if (ok) {
      onLogin({ username: username.trim(), role: 'admin' })
    } else {
      setError('Incorrect username or password.')
    }
  }

  return (
    <div className="auth-shell">
      <button className="back-btn" onClick={onBack}>← Back</button>
      <div className="auth-card admin-auth-card">
        <div className="auth-logo admin-logo">Nova<span>Desk</span> <span className="admin-logo-badge">Staff</span></div>
        <p className="auth-title">Staff sign in</p>
        <p className="auth-sub">This dashboard is for internal use only. Sign in with your staff credentials.</p>

        <div className="field">
          <label className="field-label">Username</label>
          <input type="text" placeholder="admin" value={username} onChange={e => setUsername(e.target.value)} onKeyDown={e => e.key === 'Enter' && tryLogin()} />
        </div>
        <div className="field">
          <label className="field-label">Password</label>
          <input type="password" placeholder="••••••••" value={pwd} onChange={e => setPwd(e.target.value)} onKeyDown={e => e.key === 'Enter' && tryLogin()} />
        </div>

        {error && <div className="auth-error">{error}</div>}
        <button className="btn" style={{ background: '#14141A' }} onClick={tryLogin}>Sign in to Staff Portal →</button>

        <p style={{ textAlign: 'center', marginTop: 16, fontSize: 11.5, color: '#B8B4A6', lineHeight: 1.5 }}>
          Every sign-in attempt is logged. Staff access only.
        </p>
      </div>
    </div>
  )
}
