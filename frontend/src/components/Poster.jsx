import { useState } from 'react'
import { Clapperboard, Mic2, Music } from 'lucide-react'
import { accentFor } from '../lib/palette'

const ICON = { movie: Clapperboard, music: Music, comedy: Mic2 }
// Bump when poster art is regenerated so browsers never reuse an old cached response.
const POSTER_VERSION = '2'

function posterSrc(url) {
  if (!url.startsWith('/')) return url
  return `${url}${url.includes('?') ? '&' : '?'}v=${POSTER_VERSION}`
}

/** Real poster if the title has one, otherwise a generated neon poster from its gradient. */
export default function Poster({ title, size = 'md' }) {
  const [a, b] = accentFor(title)
  const [failed, setFailed] = useState(false)
  if (title.poster_url && !failed) {
    return (
      <img
        className={`poster poster-img poster-${size}`}
        src={posterSrc(title.poster_url)}
        alt={`${title.name} poster`}
        onError={() => setFailed(true)}
        loading="lazy"
        decoding="async"
        draggable={false}
      />
    )
  }
  const Icon = ICON[title.kind] ?? Clapperboard
  return (
    <div
      className={`poster poster-${size} poster-gen`}
      style={{ '--a': a, '--b': b }}
      role="img"
      aria-label={`${title.name} poster`}
    >
      <div className="poster-orb" />
      <div className="poster-orb two" />
      <Icon className="poster-icon" size={size === 'lg' ? 44 : 26} strokeWidth={1.6} />
      <div className="poster-text">
        <span className="poster-genre">{title.genres?.[0]}</span>
        <strong>{title.name}</strong>
        {title.tagline && size !== 'sm' && <em>{title.tagline}</em>}
      </div>
    </div>
  )
}
