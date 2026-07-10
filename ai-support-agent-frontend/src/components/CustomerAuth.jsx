import { useState } from 'react'

export default function CustomerAuth({ onLogin, onBack }) {
  const [mode, setMode]     = useState('login') // login | register
  const [name, setName]     = useState('')
  const [email, setEmail]   = useState('')
  const [pwd, setPwd]       = useState('')
  const [error, setError]   = useState('')

  // Simple localStorage-based "accounts" — demo only
  const getAccounts = () => {
    try { return JSON.parse(localStorage.getItem('nd_accounts') || '{}') } catch { return {} }
  }
  const saveAccounts = a => localStorage.setItem('nd_accounts', JSON.stringify(a))

  const handleSubmit = () => {
    setError('')
    if (!email.trim() || !pwd.trim()) { setError('Please fill in all fields.'); return }

    const accounts = getAccounts()

    if (mode === 'register') {
      if (!name.trim()) { setError('Please enter your name.'); return }
      if (accounts[email.toLowerCase()]) { setError('An account with this email already exists.'); return }
      const customer = { name: name.trim(), email: email.toLowerCase() }
      accounts[email.toLowerCase()] = { name: name.trim(), pwd }
      saveAccounts(accounts)
      onLogin(customer)
    } else {
      const acc = accounts[email.toLowerCase()]
      if (!acc || acc.pwd !== pwd) { setError('Incorrect email or password.'); return }
      onLogin({ name: acc.name, email: email.toLowerCase() })
    }
  }

  return (
    <div className="auth-shell">
      <button className="back-btn" onClick={onBack}>← Back</button>
      <div className="auth-card">
        <div className="auth-logo">Nova<span>Desk</span></div>
        <div className="auth-tabs">
          <button className={mode === 'login' ? 'active' : ''} onClick={() => { setMode('login'); setError('') }}>Sign in</button>
          <button className={mode === 'register' ? 'active' : ''} onClick={() => { setMode('register'); setError('') }}>Create account</button>
        </div>

        <p className="auth-title">{mode === 'login' ? 'Welcome back' : 'Create your account'}</p>
        <p className="auth-sub">{mode === 'login' ? 'Sign in to view your tickets and get support.' : 'Create an account to track your support requests.'}</p>

        {mode === 'register' && (
          <div className="field">
            <label className="field-label">Full name</label>
            <input type="text" placeholder="Jane Smith" value={name} onChange={e => setName(e.target.value)} onKeyDown={e => e.key === 'Enter' && handleSubmit()} />
          </div>
        )}
        <div className="field">
          <label className="field-label">Email address</label>
          <input type="email" placeholder="jane@company.com" value={email} onChange={e => setEmail(e.target.value)} onKeyDown={e => e.key === 'Enter' && handleSubmit()} />
        </div>
        <div className="field">
          <label className="field-label">Password</label>
          <input type="password" placeholder="••••••••" value={pwd} onChange={e => setPwd(e.target.value)} onKeyDown={e => e.key === 'Enter' && handleSubmit()} />
        </div>

        {error && <div className="auth-error">{error}</div>}

        <button className="btn" onClick={handleSubmit}>
          {mode === 'login' ? 'Sign in →' : 'Create account →'}
        </button>

        <p className="auth-switch">
          {mode === 'login' ? "Don't have an account?" : 'Already have an account?'}
          {' '}<button className="link-btn" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>
            {mode === 'login' ? 'Create one' : 'Sign in'}
          </button>
        </p>
      </div>
    </div>
  )
}
