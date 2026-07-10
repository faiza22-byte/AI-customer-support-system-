export default function Landing({ onCustomerClick, onAdminClick }) {
  return (
    <div className="landing-shell">
      <div className="landing-logo">Nova<span>Desk</span></div>
      <h1 className="landing-title">How can we help you today?</h1>
      <p className="landing-sub">AI-powered support — most questions answered instantly, complex issues escalated to a specialist.</p>

      <div className="landing-cards">
        <button className="landing-card primary" onClick={onCustomerClick}>
          <div className="landing-card-icon">💬</div>
          <div className="landing-card-label">Customer Support</div>
          <div className="landing-card-desc">Submit a ticket, track your requests, and get instant AI answers.</div>
          <div className="landing-card-cta">Get help →</div>
        </button>

        <button className="landing-card" onClick={onAdminClick}>
          <div className="landing-card-icon">⚙️</div>
          <div className="landing-card-label">Staff Portal</div>
          <div className="landing-card-desc">Manage escalated tickets, view live metrics, and reply to customers.</div>
          <div className="landing-card-cta">Sign in →</div>
        </button>
      </div>

      <p className="landing-foot">Typically responds in under 5 seconds · Human escalation within 1 business day</p>
    </div>
  )
}
