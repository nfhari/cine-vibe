import { AnimatePresence, motion } from 'framer-motion'
import { AlarmClock, ArrowLeft, CreditCard, Lock, TimerReset } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { ErrorBox } from '../components/Skeleton'
import { api } from '../lib/api'
import { fmtDate, fmtTime, inr, mmss } from '../lib/format'
import { useAsync } from '../lib/useAsync'

const POLL_MS = 3000

function Seat({ seat, selected, onToggle }) {
  const taken = seat.status === 'booked' || (seat.status === 'held' && !seat.mine)
  const state = selected ? 'selected' : seat.status === 'booked' ? 'booked' : taken ? 'held' : 'free'
  return (
    <motion.button
      className={`seat seat-${state} ${seat.tier === 'premium' ? 'premium' : ''}`}
      disabled={taken}
      onClick={() => onToggle(seat.label)}
      whileTap={{ scale: 0.85 }}
      animate={selected ? { scale: [1, 1.18, 1] } : { scale: 1 }}
      aria-pressed={selected}
      aria-label={`Seat ${seat.label}${taken ? (seat.status === 'booked' ? ', booked' : ', held by someone else') : ''}`}
      title={seat.status === 'held' && !seat.mine ? `${seat.label} is being booked by someone else` : seat.label}
    >
      {state === 'held' ? <Lock size={10} /> : seat.number}
    </motion.button>
  )
}

function Countdown({ remaining, total }) {
  const pct = Math.max(0, Math.min(1, remaining / total))
  const urgent = remaining <= 30
  return (
    <div className={`countdown ${urgent ? 'urgent' : ''}`} role="timer" aria-live="off">
      <svg viewBox="0 0 36 36" aria-hidden>
        <circle cx="18" cy="18" r="15.5" className="track" />
        <circle cx="18" cy="18" r="15.5" className="bar" style={{ strokeDashoffset: 97.4 * (1 - pct) }} />
      </svg>
      <div>
        <strong>{mmss(remaining)}</strong>
        <small>Seats held for you</small>
      </div>
    </div>
  )
}

function PaymentSheet({ open, onClose, amount, seats, onPaid, showId }) {
  const [form, setForm] = useState({ customer_name: '', customer_email: '', card_number: '4242 4242 4242 4242' })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setErr('')
    try {
      const booking = await api.book({ show_id: showId, ...form, customer_email: form.customer_email || null })
      onPaid(booking)
    } catch (ex) {
      setErr(ex.status === 410 ? 'expired' : ex.message)
      if (ex.status === 410) onPaid(null)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AnimatePresence>
      {open && (
        <motion.div className="modal-backdrop" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}>
          <motion.form
            className="modal sheet"
            onSubmit={submit}
            onClick={(e) => e.stopPropagation()}
            initial={{ y: '100%' }}
            animate={{ y: 0 }}
            exit={{ y: '100%' }}
            transition={{ type: 'spring', damping: 28, stiffness: 280 }}
          >
            <h2>
              <CreditCard size={22} /> Pay {inr(amount)}
            </h2>
            <p className="muted small">Seats {seats.join(', ')} · Demo checkout, no real money moves.</p>
            <label>
              Name on ticket
              <input required value={form.customer_name} onChange={set('customer_name')} placeholder="Your name" autoFocus />
            </label>
            <label>
              Email for your tickets
              <input required type="email" value={form.customer_email} onChange={set('customer_email')} placeholder="you@example.com" />
              <small className="muted">We'll email your QR ticket here.</small>
            </label>
            <label>
              Card number
              <input required inputMode="numeric" value={form.card_number} onChange={set('card_number')} />
              <small className="muted">Any 12–19 digits work. A number ending in 0000 is declined, to try the error path.</small>
            </label>
            {err && err !== 'expired' && <p className="form-error">{err}</p>}
            <button className="btn btn-primary wide" disabled={busy}>
              {busy ? 'Processing…' : `Pay ${inr(amount)}`}
            </button>
          </motion.form>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

export default function SeatsPage() {
  const { id } = useParams()
  const showId = Number(id)
  const [params] = useSearchParams()
  const count = Math.min(10, Math.max(1, Number(params.get('count')) || 2))
  const navigate = useNavigate()

  const show = useAsync(() => api.show(showId), [showId])
  const [map, setMap] = useState(null)
  const [mapError, setMapError] = useState(null)
  const [selected, setSelected] = useState([])
  const [deadline, setDeadline] = useState(null) // client-clock ms
  const [remaining, setRemaining] = useState(null)
  const [toast, setToast] = useState('')
  const [paying, setPaying] = useState(false)
  const [expired, setExpired] = useState(false)
  const reqSeq = useRef(0)
  const booked = useRef(false)
  const selectedRef = useRef(selected)
  useEffect(() => {
    selectedRef.current = selected
  }, [selected])

  const flash = useCallback((msg) => {
    setToast(msg)
    setTimeout(() => setToast(''), 3200)
  }, [])

  const toClientTime = (iso, serverIso) => Date.now() + (new Date(iso) - new Date(serverIso))

  const refresh = useCallback(async () => {
    try {
      const m = await api.seats(showId)
      setMap(m)
      setMapError(null)
      const mine = m.seats.filter((s) => s.mine).map((s) => s.label)
      if (m.my_hold_expires_at) setDeadline(toClientTime(m.my_hold_expires_at, m.server_time))
      // Resume a hold after a reload (only on first load, when nothing is selected locally).
      if (!selectedRef.current.length && mine.length && reqSeq.current === 0) setSelected(mine)
      return m
    } catch (e) {
      setMapError(e)
    }
  }, [showId])

  useEffect(() => {
    refresh()
    const t = setInterval(refresh, POLL_MS)
    return () => clearInterval(t)
  }, [refresh])

  // Release the hold when leaving the page without paying.
  useEffect(
    () => () => {
      if (!booked.current) api.release(showId).catch(() => {})
    },
    [showId],
  )

  // Countdown tick.
  useEffect(() => {
    if (!deadline || !selected.length) {
      setRemaining(null)
      return
    }
    const tick = () => {
      const left = (deadline - Date.now()) / 1000
      setRemaining(left)
      if (left <= 0) {
        setExpired(true)
        setPaying(false)
        setSelected([])
        setDeadline(null)
        api.release(showId).catch(() => {})
        refresh()
      }
    }
    tick()
    const t = setInterval(tick, 250)
    return () => clearInterval(t)
  }, [deadline, selected.length, showId, refresh])

  const syncHold = async (labels) => {
    const seq = ++reqSeq.current
    try {
      if (!labels.length) {
        await api.release(showId)
        if (seq === reqSeq.current) setDeadline(null)
      } else {
        const res = await api.hold(showId, labels)
        if (seq !== reqSeq.current) return
        setDeadline(toClientTime(res.expires_at, res.server_time))
      }
    } catch (e) {
      if (seq !== reqSeq.current) return
      if (e.status === 409) {
        const taken = e.detail?.taken ?? []
        flash(`Oops, ${taken.join(', ') || 'a seat'} was just grabbed by someone else.`)
        const keep = labels.filter((l) => !taken.includes(l))
        setSelected(keep)
        if (keep.length) syncHold(keep)
      } else {
        flash(e.message)
      }
      refresh()
    }
  }

  const toggle = (label) => {
    setExpired(false)
    let next
    if (selected.includes(label)) next = selected.filter((l) => l !== label)
    else if (selected.length >= count) next = [...selected.slice(1), label] // swap out the oldest pick
    else next = [...selected, label]
    setSelected(next)
    syncHold(next)
  }

  const seatsByRow = useMemo(() => {
    const rows = new Map()
    for (const s of map?.seats ?? []) {
      if (!rows.has(s.row)) rows.set(s.row, [])
      rows.get(s.row).push(s)
    }
    return [...rows.entries()]
  }, [map])

  if (show.error) return <div className="page"><ErrorBox error={show.error} onRetry={show.reload} /></div>
  if (!show.data || (!map && !mapError)) return <div className="page"><div className="skeleton" style={{ height: 480, borderRadius: 24 }} /></div>

  const s = show.data
  const priceOf = (label) => {
    const seat = map?.seats.find((x) => x.label === label)
    return seat?.tier === 'premium' ? s.premium_price : s.price
  }
  const amount = selected.reduce((sum, l) => sum + priceOf(l), 0)
  const perRow = map?.seats_per_row ?? 12
  const aisles = new Set([3, perRow - 3])
  const isLive = s.title.kind !== 'movie'

  return (
    <div className="page seats-page">
      <div className="seats-header">
        <button className="icon-btn" onClick={() => navigate(-1)} aria-label="Back">
          <ArrowLeft />
        </button>
        <div>
          <h1>{s.title.name}</h1>
          <p className="muted">
            {s.venue.name} · {s.screen} · {fmtDate(s.starts_at)}, {fmtTime(s.starts_at)} · {s.format}
          </p>
        </div>
        {remaining != null && <Countdown remaining={remaining} total={map?.hold_seconds ?? 120} />}
      </div>

      {mapError && <ErrorBox error={mapError} onRetry={refresh} />}

      <div className="seat-stage glass">
        <div className="screen">{isLive ? 'STAGE' : 'SCREEN THIS WAY'}</div>
        <div className="seat-scroll">
          <div className="seat-grid">
            {seatsByRow.map(([row, seats]) => (
              <div className={`seat-row ${seats[0].tier}`} key={row}>
                <span className="row-label">{row}</span>
                {seats.map((seat) => (
                  <span key={seat.label} className={aisles.has(seat.number) ? 'aisle-after' : ''}>
                    <Seat seat={seat} selected={selected.includes(seat.label)} onToggle={toggle} />
                  </span>
                ))}
                <span className="row-label">{row}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="legend">
          <span><i className="seat-dot free" /> Available</span>
          <span><i className="seat-dot selected" /> Your pick</span>
          <span><i className="seat-dot held" /> Being booked</span>
          <span><i className="seat-dot booked" /> Sold</span>
          <span><i className="seat-dot premium" /> Recliner {inr(s.premium_price)}</span>
        </div>
      </div>

      <motion.div className="checkout-bar" initial={{ y: 100 }} animate={{ y: 0 }}>
        <div>
          <strong>
            {selected.length}/{count} seats {selected.length ? `· ${selected.join(', ')}` : ''}
          </strong>
          <p className="muted small">
            {selected.length < count ? `Pick ${count - selected.length} more` : 'All set! Seats are frozen for you until the timer ends.'}
          </p>
        </div>
        <button className="btn btn-primary" disabled={selected.length !== count} onClick={() => setPaying(true)}>
          Pay {inr(amount)}
        </button>
      </motion.div>

      <AnimatePresence>
        {toast && (
          <motion.div className="toast" initial={{ y: 40, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: 40, opacity: 0 }} role="status">
            {toast}
          </motion.div>
        )}
      </AnimatePresence>

      <PaymentSheet
        open={paying}
        onClose={() => setPaying(false)}
        amount={amount}
        seats={selected}
        showId={showId}
        onPaid={(booking) => {
          if (!booking) {
            setPaying(false)
            setExpired(true)
            setSelected([])
            setDeadline(null)
            refresh()
            return
          }
          booked.current = true
          navigate(`/ticket/${booking.code}`, { state: { justBooked: true } })
        }}
      />

      <AnimatePresence>
        {expired && (
          <motion.div className="modal-backdrop" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <motion.div className="modal center" initial={{ scale: 0.9 }} animate={{ scale: 1 }}>
              <AlarmClock size={44} className="accent" />
              <h2>Time&apos;s up!</h2>
              <p className="muted">Payment wasn&apos;t completed within 2 minutes, so we released your seats for others.</p>
              <button className="btn btn-primary wide" onClick={() => setExpired(false)}>
                <TimerReset size={18} /> Pick seats again
              </button>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
