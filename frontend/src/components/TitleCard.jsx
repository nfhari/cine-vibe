import { motion } from 'framer-motion'
import { CalendarDays } from 'lucide-react'
import { Link } from 'react-router-dom'
import { fmtDate, kindLabel } from '../lib/format'
import Poster from './Poster'
import { RatingBadge } from './Stars'

export default function TitleCard({ title, index = 0 }) {
  return (
    <motion.article
      className="title-card"
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-40px' }}
      transition={{ type: 'spring', stiffness: 220, damping: 22, delay: Math.min(index, 8) * 0.05 }}
      whileHover={{ y: -8, rotate: index % 2 ? 1.2 : -1.2, transition: { type: 'spring', stiffness: 300, damping: 15 } }}
      whileTap={{ scale: 0.97 }}
    >
      <Link to={`/title/${title.id}`} className="title-card-link" aria-label={`${title.name}: see shows and timings`}>
        <div className="title-card-poster">
          <Poster title={title} />
          {title.is_upcoming ? (
            <span className="chip chip-glow">
              <CalendarDays size={12} /> {fmtDate(title.release_date)}
            </span>
          ) : (
            <span className="chip">
              <RatingBadge avg={title.avg_rating} count={title.rating_count} />
            </span>
          )}
          <span className="title-card-cta">{title.is_upcoming ? 'View details' : 'Book tickets'}</span>
        </div>
        <div className="title-card-body">
          <h3>{title.name}</h3>
          <p className="muted">
            {title.kind === 'movie' ? `${title.certificate} · ${title.language}` : kindLabel[title.kind]}
            {' · '}
            {title.genres.slice(0, 2).join(', ')}
          </p>
        </div>
      </Link>
    </motion.article>
  )
}
