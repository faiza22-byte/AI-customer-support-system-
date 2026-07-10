const STEPS = [
  ['Ticket received', 'Your request has been logged and our team notified'],
  ['Agent assigned', 'A specialist will be assigned to your case'],
  ['Under review', 'Your question is being personally reviewed'],
  ['Response sent', "You'll get a reply within 1 business day"],
]

function CheckIcon({ dark = false }) {
  return (
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
      <path d="M5 13l4 4L19 7" stroke={dark ? '#1F6F5C' : '#fff'} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function TicketIcon() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
      <path d="M3 9a2 2 0 012-2h14a2 2 0 012 2v1.5a1.5 1.5 0 000 3V15a2 2 0 01-2 2H5a2 2 0 01-2-2v-1.5a1.5 1.5 0 000-3V9z" stroke="#fff" strokeWidth="1.8" strokeLinejoin="round" />
    </svg>
  )
}

function StepDot({ index }) {
  return (
    <div style={{
      width: 34, height: 34, background: '#F0F5F3', borderRadius: '50%',
      display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0
    }}>
      <span className="serif" style={{ fontSize: 14, fontWeight: 600, color: '#1F6F5C' }}>{index}</span>
    </div>
  )
}

export default function ResultCard({ result, onAskAnother }) {
  const escalated = result.escalated
  const ticketRef = result.ticket_id || 'T0001'

  return (
    <div>
      <div className="grid-32">
        {!escalated ? (
          <>
            <div>
              <div className="resolved-card">
                <div className="resolved-icon-badge"><CheckIcon /></div>
                <div className="resolved-title">We found your answer</div>
                <div className="resolved-sub">Our AI assistant resolved your question instantly.</div>
                <div className="answer-box">{result.answer}</div>
              </div>

              {result.sources && result.sources.length > 0 && (
                <div style={{ marginTop: 16 }}>
                  <p className="section-title" style={{ marginBottom: 8 }}>Sources used</p>
                  {result.sources.map((s, i) => (
                    <span className="source-chip" key={i}>{s}</span>
                  ))}
                </div>
              )}
            </div>

            <div>
              <p className="section-title">Was this helpful?</p>
              <div className="card-sm">
                <div style={{ display: 'flex', gap: 10 }}>
                  <button className="btn secondary small" style={{ flex: 1 }}>Yes, thanks</button>
                  <button className="btn secondary small" style={{ flex: 1 }}>Not quite</button>
                </div>
                <div style={{ marginTop: 14 }}>
                  <span className="score-pill">Answered instantly</span>
                  <span className="score-pill mono">{ticketRef}</span>
                </div>
              </div>
              <div className="infobox" style={{ marginTop: 16 }}>
                Not satisfied with this answer? Click <strong>Ask Another Question</strong> below to submit a new ticket and our team will personally review it.
              </div>
            </div>
          </>
        ) : (
          <>
            <div>
              <div className="escalated-card">
                <div className="escalated-icon-badge"><TicketIcon /></div>
                <div className="escalated-title">
                  {result.humanReply ? 'Your team has replied' : 'Your ticket has been submitted'}
                </div>
                <div className="escalated-sub">
                  {result.humanReply ? (
                    <>Good news — <strong>{result.resolvedBy || 'a member of our team'}</strong> just answered your question below.</>
                  ) : (
                    <>
                      Our support team has been notified and will personally review your question.<br /><br />
                      <strong>Expected response time: within 1 business day</strong><br /><br />
                      You'll receive an email confirmation at the address you provided.
                    </>
                  )}
                </div>
                <div className="ticket-ref">Ticket ID: {ticketRef}</div>
              </div>

              {result.humanReply && (
                <div className="answer-box" style={{ marginTop: 16, borderColor: '#C9E4DA', background: '#F6FBF9' }}>
                  {result.humanReply}
                </div>
              )}

              <div className="infobox" style={{ marginTop: 16 }}>
                Keep your <strong>Ticket ID</strong> handy — our team will reference it in their reply. For urgent issues, reply directly to the confirmation email.
              </div>
            </div>

            <div className="card-sm">
              {result.humanReply ? (
                <>
                  <p className="section-title">Resolved</p>
                  <div style={{ display: 'flex', gap: 13, alignItems: 'flex-start' }}>
                    <div style={{ width: 34, height: 34, background: '#F0F7F4', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                      <CheckIcon dark />
                    </div>
                    <div>
                      <p style={{ fontSize: 13.5, fontWeight: 600, color: '#14141A', margin: '0 0 2px' }}>Answered by {result.resolvedBy || 'our team'}</p>
                      <p style={{ fontSize: 12.5, color: '#8B8778', margin: 0, lineHeight: 1.5 }}>This ticket is now closed. Reply to the confirmation email if you have follow-up questions.</p>
                    </div>
                  </div>
                </>
              ) : (
                <>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
                    <p className="section-title" style={{ margin: 0 }}>What happens next</p>
                    <span className="score-pill" style={{ margin: 0 }}>
                      <span style={{ width: 6, height: 6, borderRadius: '50%', background: '#1F6F5C', display: 'inline-block' }} />
                      Listening live
                    </span>
                  </div>
                  {STEPS.map(([title, desc], i) => (
                    <div key={title} style={{ display: 'flex', gap: 13, marginBottom: 18, alignItems: 'flex-start' }}>
                      <StepDot index={i + 1} />
                      <div>
                        <p style={{ fontSize: 13.5, fontWeight: 600, color: '#14141A', margin: '0 0 2px' }}>{title}</p>
                        <p style={{ fontSize: 12.5, color: '#8B8778', margin: 0, lineHeight: 1.5 }}>{desc}</p>
                      </div>
                    </div>
                  ))}
                  <p style={{ fontSize: 11.5, color: '#B8B4A6', marginTop: 4 }}>
                    This page updates automatically the moment someone replies — no need to refresh.
                  </p>
                </>
              )}
            </div>
          </>
        )}
      </div>

      <div style={{ marginTop: 22 }}>
        <button className="btn secondary" style={{ width: 'auto', padding: '11px 26px' }} onClick={onAskAnother}>
          ← Ask Another Question
        </button>
      </div>
    </div>
  )
}
