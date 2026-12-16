export const inr = (n) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n)

export const fmtTime = (iso) => new Date(iso).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })

export const fmtDate = (iso, opts = {}) =>
  new Date(iso).toLocaleDateString([], { weekday: 'short', day: 'numeric', month: 'short', ...opts })

export const fmtDuration = (min) => `${Math.floor(min / 60)}h ${min % 60}m`

/** Local calendar day key (YYYY-MM-DD) so shows group by the user's own date. */
export const dayKey = (iso) => {
  const d = new Date(iso)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export const mmss = (secs) => {
  const s = Math.max(0, Math.ceil(secs))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export const kindLabel = { movie: 'Movie', music: 'Music show', comedy: 'Stand-up' }

export const mapsEmbed = (v) => `https://maps.google.com/maps?q=${v.lat},${v.lng}&z=15&output=embed`
export const mapsDirections = (v) =>
  `https://www.google.com/maps/dir/?api=1&destination=${v.lat},${v.lng}&travelmode=driving`
