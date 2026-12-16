export function CardSkeletons({ n = 6 }) {
  return (
    <div className="card-grid">
      {Array.from({ length: n }, (_, i) => (
        <div key={i} className="skeleton-card">
          <div className="skeleton poster-md" />
          <div className="skeleton line" />
          <div className="skeleton line short" />
        </div>
      ))}
    </div>
  )
}

export function ErrorBox({ error, onRetry }) {
  return (
    <div className="error-box" role="alert">
      <strong>Something went wrong.</strong>
      <p className="muted">{error?.message || String(error)}</p>
      {onRetry && (
        <button className="btn btn-ghost small" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  )
}
