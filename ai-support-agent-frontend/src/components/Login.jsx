import { useState } from 'react'

const ADMIN_USERNAME = (window.__APP_CONFIG__ && window.__APP_CONFIG__.ADMIN_USERNAME)
  || import.meta.env.VITE_ADMIN_USERNAME
  || 'admin'

const ADMIN_PASSWORD = (window.__APP_CONFIG__ && window.__APP_CONFIG__.ADMIN_PASSWORD)
  || import.meta.env.VITE_ADMIN_PASSWORD
  || 'admin123'

function LockIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
      <rect x="5" y="11" width="14" height="9" rx="2" stroke="#fff" strokeWidth="1.8" />
      <path d="M8 11V7a4 4 0 018 0v4" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  )
}

export default function Login({ onSuccess, onBack, onAttempt }) {
  const [username, setUsername] = useState('')
  const [pwd, setPwd] = useState('')
  const [remember, setRemember] = useState(true)
  const [error, setError] = useState('')

  const tryEnter = () => {
    const ok = username.trim().toLowerCase() === ADMIN_USERNAME.toLowerCase() && pwd === ADMIN_PASSWORD
    if (onAttempt) onAttempt(ok, username.trim())
    if (ok) {
      setError('')
      onSuccess(remember)
    } else {
      setError('Incorrect username or password.')
    }
  }

  return (
    <div className="login-wrap">
      <div className="login-card">
        <div className="login-icon"><LockIcon /></div>
        <p className="login-title">Staff sign in</p>
        <p className="login-sub">This dashboard is for internal use only. Sign in with your staff credentials to continue.</p>

        <div className="field">
          <label className="field-label">Username</label>
          <input
            type="text"
            placeholder="admin"
            value={username}
            onChange={e => setUsername(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && tryEnter()}
          />
        </div>

        <div className="field" style={{ marginBottom: 6 }}>
          <label className="field-label">Password</label>
          <input
            type="password"
            placeholder="••••••••"
            value={pwd}
            onChange={e => setPwd(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && tryEnter()}
          />
        </div>

        <label className="login-remember">
          <input type="checkbox" checked={remember} onChange={e => setRemember(e.target.checked)} />
          Keep me signed in on this device
        </label>

        <button className="btn" onClick={tryEnter}>Sign in →</button>
        <div style={{ marginTop: 10 }}>
          <button className="btn secondary" onClick={onBack}>← Back to Support</button>
        </div>
        {error && <p className="login-error">{error}</p>}

        <p className="login-footnote">
          Every sign-in attempt is recorded in the Activity Log for this session.
        </p>
      </div>
    </div>
  )
}
