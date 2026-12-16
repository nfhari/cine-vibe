import { AnimatePresence, motion } from 'framer-motion'
import { CalendarDays, ChevronDown, Clock, Languages, MapPin, Users } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import MapView from '../components/MapView'
import Poster from '../components/Poster'
import { ErrorBox } from '../components/Skeleton'
import { RatingBadge, StarInput } from '../components/Stars'
import TicketCountModal from '../components/TicketCountModal'
import { api } from '../lib/api'
import { useCity } from '../lib/city'
import { accentFor } from '../lib/palette'
import { dayKey, fmtDate, fmtDuration, fmtTime, inr, kindLabel } from '../lib/format'
import { useAsync } from '../lib/useAsync'

function RateBox({ title, onRated }) {
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')
  if (title.is_upcoming) return null
  const rate = async (stars) => {
    setBusy(true)
    try {
      const r = await api.rate(title.id, stars)
      onRated(r)
      setMsg(stars >= 4 ? 'Love it! Thanks for rating 💜' : 'Thanks for your rating!')
    } catch (e) {
      setMsg(e.message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="glass rate-box">
      <div>
        <strong>{title.my_rating ? 'Your rating' : `Rate this ${kindLabel[title.kind].toLowerCase()}`}</strong>
        <p className="muted small">Tap a star. You can change it anytime.</p>
      </div>
      <StarInput value={title.my_rating} onChange={rate} disabled={busy} />
      <AnimatePresence>
        {msg && (
          <motion.p className="small accent" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            {msg}
          </motion.p>
        )}
      </AnimatePresence>
    </div>
  )
}

function availability(slot) {
  const ratio = slot.seats_left / Math.max(1, slot.total_seats)
  if (slot.seats_left === 0) return 'sold'
  if (ratio < 0.25) return 'fast'
  return 'ok'
}

function VenueRow({ group, onPick }) {
  const [showMap, setShowMap] = useState(false)
  const { venue, shows } = group
  return (
    <motion.div layout className="venue-row glass">
      <div className="venue-info">
        <h3>
          {venue.name} <span className="pill tiny">{venue.city}</span>
        </h3>
        <button className="link-btn" onClick={() => setShowMap((s) => !s)} aria-expanded={showMap}>
          <MapPin size={14} /> {venue.address}
          <ChevronDown size={14} className={showMap ? 'flip' : ''} />
        </button>
      </div>
      <div className="slots">
        {shows.map((s) => {
          const state = availability(s)
          return (
            <button
              key={s.id}
              className={`slot slot-${state}`}
              disabled={state === 'sold'}
              onClick={() => onPick(s, venue)}
              title={`${s.seats_left} of ${s.total_seats} seats left · from ${inr(s.price)}`}
            >
              <span>{fmtTime(s.starts_at)}</span>
              <small>
                {s.format} · {state === 'sold' ? 'Sold out' : state === 'fast' ? 'Filling fast' : inr(s.price)}
              </small>
            </button>
          )
        })}
      </div>
      <AnimatePresence>
        {showMap && (
          <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }} className="overflow-hidden">
            <MapView venue={venue} />
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  )
}

export default function TitlePage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const title = useAsync(() => api.title(id), [id])
  const { city, setCity } = useCity()
  const shows = useAsync(() => api.titleShows(id, city), [id, city])
  const [day, setDay] = useState(null)
  const [picked, setPicked] = useState(null)

  // Group all upcoming shows by the user's local day, then by venue.
  const days = useMemo(() => {
    const byDay = new Map()
    for (const g of shows.data ?? []) {
      for (const s of g.shows) {
        const k = dayKey(s.starts_at)
        if (!byDay.has(k)) byDay.set(k, new Map())
        const venues = byDay.get(k)
        if (!venues.has(g.venue.id)) venues.set(g.venue.id, { venue: g.venue, shows: [] })
        venues.get(g.venue.id).shows.push(s)
      }
    }
    return [...byDay.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([k, v]) => ({ key: k, venues: [...v.values()] }))
  }, [shows.data])

  const activeDay = days.find((d) => d.key === day) ?? days[0]

  if (title.error) return <div className="page"><ErrorBox error={title.error} onRetry={title.reload} /></div>
  if (!title.data) return <div className="page"><div className="detail-hero skeleton" style={{ height: 360 }} /></div>
  const t = title.data
  const [a, b] = accentFor(t)

  return (
    <div className="page">
      <section className="detail-hero" style={{ '--a': a, '--b': b }}>
        <motion.div className="detail-poster" initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }}>
          <Poster title={t} size="lg" />
        </motion.div>
        <div className="detail-copy">
          <span className="chip">{kindLabel[t.kind]}</span>
          <h1>{t.name}</h1>
          {t.tagline && <p className="hero-tag">{t.tagline}</p>}
          <div className="meta-row">
            <RatingBadge avg={t.avg_rating} count={t.rating_count} />
            <span><Clock size={15} /> {fmtDuration(t.duration_min)}</span>
            <span><Languages size={15} /> {t.language}</span>
            <span className="cert">{t.certificate}</span>
            <span><CalendarDays size={15} /> {t.is_upcoming ? `Releases ${fmtDate(t.release_date, { year: 'numeric' })}` : `Released ${fmtDate(t.release_date)}`}</span>
          </div>
          <div className="genre-row">
            {t.genres.map((g) => (
              <span key={g} className="pill">{g}</span>
            ))}
          </div>
          <p className="description">{t.description}</p>
          {t.cast_info && (
            <p className="muted"><Users size={15} /> {t.cast_info}</p>
          )}
        </div>
      </section>

      <RateBox
        title={t}
        onRated={(r) => title.setData((d) => ({ ...d, my_rating: r.my_rating, avg_rating: r.avg_rating, rating_count: r.rating_count }))}
      />

      <section className="section">
        <div className="section-head">
          <h2>
            {t.kind === 'movie' ? 'Theatres & showtimes' : 'Venues & timings'}
            {city && <span className="muted heading-city"> in {city}</span>}
          </h2>
        </div>
        {shows.error && <ErrorBox error={shows.error} onRetry={shows.reload} />}
        {shows.loading && <div className="skeleton" style={{ height: 160, borderRadius: 20 }} />}
        {shows.data && days.length === 0 && (
          <div className="empty glass">
            <CalendarDays size={36} />
            <p>
              {t.is_upcoming
                ? `Bookings open closer to release on ${fmtDate(t.release_date)}.`
                : `No upcoming shows${city ? ` in ${city}` : ''} right now.`}
            </p>
            {city && !t.is_upcoming && (
              <button className="btn btn-ghost small" onClick={() => setCity('')}>
                Show all cities
              </button>
            )}
          </div>
        )}
        {days.length > 0 && (
          <>
            <div className="day-tabs" role="tablist">
              {days.map((d) => {
                const date = new Date(`${d.key}T00:00`)
                return (
                  <button key={d.key} role="tab" aria-selected={activeDay.key === d.key} className={`day-tab ${activeDay.key === d.key ? 'active' : ''}`} onClick={() => setDay(d.key)}>
                    <small>{date.toLocaleDateString([], { weekday: 'short' })}</small>
                    <strong>{date.getDate()}</strong>
                    <small>{date.toLocaleDateString([], { month: 'short' })}</small>
                  </button>
                )
              })}
            </div>
            <div className="legend">
              <span><i className="dot ok" /> Available</span>
              <span><i className="dot fast" /> Filling fast</span>
              <span><i className="dot sold" /> Sold out</span>
            </div>
            <motion.div layout className="venue-list" key={activeDay.key}>
              {activeDay.venues.map((g) => (
                <VenueRow key={g.venue.id} group={g} onPick={(slot, venue) => setPicked({ slot, venue })} />
              ))}
            </motion.div>
          </>
        )}
      </section>

      <TicketCountModal
        open={!!picked}
        slot={picked?.slot}
        venue={picked?.venue}
        onClose={() => setPicked(null)}
        onConfirm={(count) => navigate(`/show/${picked.slot.id}/seats?count=${count}`)}
      />
    </div>
  )
}
