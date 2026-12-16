import { motion } from 'framer-motion'
import { ChevronRight, Ticket } from 'lucide-react'
import { Link } from 'react-router-dom'
import Poster from '../components/Poster'
import { ErrorBox } from '../components/Skeleton'
import { api } from '../lib/api'
import { fmtDate, fmtTime } from '../lib/format'
import { useAsync } from '../lib/useAsync'

export default function MyTickets() {
  const { data, error, loading, reload } = useAsync(() => api.myBookings(), [])
  const now = Date.now()
  return (
    <div className="page narrow">
      <h1 className="page-title">
        <Ticket /> My tickets
      </h1>
      {loading && <div className="skeleton" style={{ height: 120, borderRadius: 20 }} />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data?.length === 0 && (
        <div className="empty glass">
          <Ticket size={40} />
          <p>No bookings yet. Your tickets will show up here.</p>
          <Link to="/" className="btn btn-primary">Find something to watch</Link>
        </div>
      )}
      <div className="booking-list">
        {data?.map((b, i) => {
          const past = new Date(b.show.starts_at).getTime() < now
          return (
            <motion.div key={b.id} initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.05 }}>
              <Link to={`/ticket/${b.code}`} className={`booking-item glass ${past ? 'past' : ''}`}>
                <Poster title={b.show.title} size="xs" />
                <div>
                  <strong>{b.show.title.name}</strong>
                  <p className="muted small">
                    {fmtDate(b.show.starts_at)} · {fmtTime(b.show.starts_at)} · {b.show.venue.name}
                  </p>
                  <p className="small">
                    {b.ticket_count} × seats {b.seats.join(', ')} {past && <span className="pill tiny">Past</span>}
                  </p>
                </div>
                <ChevronRight className="muted" />
              </Link>
            </motion.div>
          )
        })}
      </div>
    </div>
  )
}
