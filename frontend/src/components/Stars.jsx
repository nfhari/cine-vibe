import { Star } from 'lucide-react'
import { useState } from 'react'

export function RatingBadge({ avg, count }) {
  if (!avg) return <span className="rating-badge muted">New</span>
  return (
    <span className="rating-badge">
      <Star size={13} fill="currentColor" /> {avg.toFixed(1)}
      <small>({count})</small>
    </span>
  )
}

/** Interactive 1–5 star input. */
export function StarInput({ value, onChange, disabled }) {
  const [hover, setHover] = useState(0)
  const shown = hover || value || 0
  return (
    <div className="star-input" onMouseLeave={() => setHover(0)} role="radiogroup" aria-label="Your rating">
      {[1, 2, 3, 4, 5].map((n) => (
        <button
          key={n}
          type="button"
          role="radio"
          aria-checked={value === n}
          aria-label={`${n} star${n > 1 ? 's' : ''}`}
          disabled={disabled}
          className={n <= shown ? 'on' : ''}
          onMouseEnter={() => setHover(n)}
          onClick={() => onChange(n)}
        >
          <Star size={26} fill={n <= shown ? 'currentColor' : 'none'} />
        </button>
      ))}
    </div>
  )
}
