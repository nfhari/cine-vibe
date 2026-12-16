import { motion } from 'framer-motion'
import { CalendarDays, Clock, Download, Mail, MapPin, Printer, Ticket as TicketIcon, Users } from 'lucide-react'
import { QRCodeCanvas } from 'qrcode.react'
import { useRef, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import MapView from '../components/MapView'
import Poster from '../components/Poster'
import { ErrorBox } from '../components/Skeleton'
import { api } from '../lib/api'
import { fmtDate, fmtTime, inr } from '../lib/format'
import { accentFor } from '../lib/palette'
import { useAsync } from '../lib/useAsync'

const makeBits = () =>
  Array.from({ length: 36 }, (_, i) => ({
        x: (Math.random() - 0.5) * 900,
        y: 300 + Math.random() * 400,
        r: Math.random() * 720 - 360,
        c: ['#22e1ff', '#3dffa2', '#c6ff3d', '#ffb020', '#ff7a3d'][i % 5],
    d: Math.random() * 0.3,
  }))

function Confetti() {
  const [bits] = useState(makeBits)
  return (
    <div className="confetti" aria-hidden>
      {bits.map((b, i) => (
        <motion.span
          key={i}
          style={{ background: b.c }}
          initial={{ x: 0, y: -40, opacity: 1, rotate: 0 }}
          animate={{ x: b.x, y: b.y, opacity: 0, rotate: b.r }}
          transition={{ duration: 1.8, delay: b.d, ease: 'easeOut' }}
        />
      ))}
    </div>
  )
}

/** Feature 6: QR ticket with every booking detail. */
export default function TicketPage() {
  const { code } = useParams()
  const { state } = useLocation()
  const { data: b, error, reload } = useAsync(() => api.booking(code), [code])
  const qrRef = useRef(null)

  if (error) return <div className="page"><ErrorBox error={error} onRetry={reload} /></div>
  if (!b) return <div className="page"><div className="skeleton" style={{ height: 520, borderRadius: 28 }} /></div>

  const { show } = b
  // Everything a gate scanner (or a human) needs, readable even offline.
  const qrValue = JSON.stringify({
    code: b.code,
    title: show.title.name,
    venue: show.venue.name,
    screen: show.screen,
    starts_at: show.starts_at,
    seats: b.seats,
    people: b.ticket_count,
    name: b.customer_name,
  })

  const downloadQr = () => {
    const canvas = qrRef.current?.querySelector('canvas')
    if (!canvas) return
    const a = document.createElement('a')
    a.href = canvas.toDataURL('image/png')
    a.download = `${b.code}.png`
    a.click()
  }

  return (
    <div className="page ticket-page">
      {state?.justBooked && <Confetti />}
      {state?.justBooked && (
        <motion.h1 className="booked-title" initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
          You&apos;re going! 🎉
        </motion.h1>
      )}
      {state?.justBooked && b.customer_email && (
        <p className="muted emailed-note">
          <Mail size={15} /> Your tickets are on their way to <strong>{b.customer_email}</strong>
        </p>
      )}
      <motion.article
        className="ticket"
        initial={{ opacity: 0, y: 30, rotateX: 12 }}
        animate={{ opacity: 1, y: 0, rotateX: 0 }}
        transition={{ type: 'spring', stiffness: 90, damping: 16 }}
        style={{ '--a': accentFor(show.title)[0], '--b': accentFor(show.title)[1] }}
      >
        <div className="ticket-top">
          <Poster title={show.title} size="sm" />
          <div>
            <span className="chip">{b.status === 'confirmed' ? 'Confirmed' : b.status}</span>
            <h2>{show.title.name}</h2>
            <p className="muted">
              {show.title.language} · {show.format} · {show.title.certificate}
            </p>
          </div>
        </div>
        <div className="ticket-grid">
          <div><small>Date</small><strong><CalendarDays size={15} /> {fmtDate(show.starts_at, { year: 'numeric' })}</strong></div>
          <div><small>Time</small><strong><Clock size={15} /> {fmtTime(show.starts_at)}</strong></div>
          <div><small>People</small><strong><Users size={15} /> {b.ticket_count}</strong></div>
          <div><small>Seats</small><strong>{b.seats.join(', ')}</strong></div>
          <div className="span2"><small>Venue</small><strong><MapPin size={15} /> {show.venue.name} · {show.screen}</strong></div>
          <div><small>Name</small><strong>{b.customer_name}</strong></div>
          <div><small>Paid</small><strong>{inr(b.amount)}</strong></div>
        </div>
        <div className="ticket-tear" aria-hidden />
        <div className="ticket-qr" ref={qrRef}>
          <QRCodeCanvas value={qrValue} size={180} level="M" marginSize={2} bgColor="#ffffff" fgColor="#0b0a14" />
          <div>
            <small>Booking ID</small>
            <strong className="code">{b.code}</strong>
            <p className="muted small">Show this QR at the entrance.</p>
          </div>
        </div>
      </motion.article>

      <div className="ticket-actions no-print">
        <button className="btn btn-ghost" onClick={downloadQr}>
          <Download size={17} /> Save QR
        </button>
        <button className="btn btn-ghost" onClick={() => window.print()}>
          <Printer size={17} /> Print ticket
        </button>
        <Link className="btn btn-ghost" to="/tickets">
          <TicketIcon size={17} /> All my tickets
        </Link>
      </div>

      <section className="section no-print">
        <div className="section-head">
          <h2>Getting there</h2>
        </div>
        <MapView venue={show.venue} height={280} />
      </section>
    </div>
  )
}
