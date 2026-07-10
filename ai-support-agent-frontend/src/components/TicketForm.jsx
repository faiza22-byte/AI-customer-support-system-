import { useState } from 'react'

const CATEGORIES = ['Billing & Payments','Account & Settings','Technical Issue','Features & How-to','Integrations','Other']
const TOPICS = [['💳','Billing & Subscription'],['👥','Team & Permissions'],['🔗','Integrations'],['🔒','Security & SSO'],['📦','Features & Limits'],['🛠','Troubleshooting']]

export default function TicketForm({ onSubmit, submitting, history = [], hideHistory = false }) {
  const [category, setCategory] = useState(CATEGORIES[0])
  const [question, setQuestion] = useState('')
  const [error, setError]       = useState('')

  const handleSubmit = () => {
    if (!question.trim()) { setError('Please describe your issue before submitting.'); return }
    setError('')
    onSubmit({ category, question: question.trim() })
  }

  return (
    <div className={hideHistory ? '' : 'grid-32'}>
      <div className="card">
        <p className="serif" style={{ fontSize: 22, fontWeight: 600, color: '#14141A', marginBottom: 5 }}>How can we help you?</p>
        <p style={{ fontSize: 14, color: '#8B8778', marginBottom: 28, lineHeight: 1.6 }}>
          Our AI support agent responds instantly. Complex questions are escalated to a specialist.
        </p>

        <div className="field">
          <label className="field-label">Category</label>
          <select value={category} onChange={e => setCategory(e.target.value)}>
            {CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>

        <div className="field">
          <label className="field-label">Describe your issue</label>
          <textarea placeholder="e.g. How do I invite team members to my workspace?" value={question} onChange={e => setQuestion(e.target.value)} />
        </div>

        {error && <p style={{ color: '#B4472E', fontSize: 13, marginBottom: 12, fontWeight: 500 }}>{error}</p>}

        <button className="btn" onClick={handleSubmit} disabled={submitting}>
          {submitting ? 'Submitting…' : 'Submit Ticket →'}
        </button>
      </div>

      {!hideHistory && (
        <div>
          {history.length > 0 ? (
            <>
              <p className="section-title">Recent tickets this session</p>
              <div className="card-sm">
                {history.slice(-5).reverse().map((h,i) => (
                  <div className="trow" key={i}>
                    <div className="tstatus" style={{ background: h.escalated ? '#B8763E' : '#1F6F5C' }} />
                    <p className="tq">{h.question.length > 55 ? h.question.slice(0,55)+'...' : h.question}</p>
                    <span className="ttime">{h.timestamp}</span>
                    <span className={`tbadge ${h.escalated ? 'tbadge-amber' : 'tbadge-green'}`}>{h.escalated ? 'Pending' : 'Resolved'}</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="card-sm">
              <p className="section-title">What our AI can help with</p>
              {TOPICS.map(([icon,label]) => (
                <div className="topic-row" key={label}>
                  <span className="topic-icon">{icon}</span>
                  <span className="topic-label">{label}</span>
                </div>
              ))}
            </div>
          )}
          <div className="infobox" style={{ marginTop: 12 }}>
            Most questions are answered instantly. Complex issues are escalated to a specialist within <strong>1 business day</strong>.
          </div>
        </div>
      )}
    </div>
  )
}
