export default function ProgressBar({ label, value = 0, color = '#2563EB' }) {
  const pct = Math.round((value || 0) * 100)
  return (
    <div className="pbar-wrap">
      <div className="pbar-row">
        <span>{label}</span>
        <strong>{pct}%</strong>
      </div>
      <div className="pbar-bg">
        <div className="pbar-fill" style={{ width: `${pct}%`, background: color }} />
      </div>
    </div>
  )
}
