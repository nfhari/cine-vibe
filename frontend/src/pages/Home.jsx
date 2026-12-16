import { motion } from 'framer-motion'
import { ArrowRight, Clapperboard, Flame, Languages, Mic2, Music, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import Poster from '../components/Poster'
import { CardSkeletons, ErrorBox } from '../components/Skeleton'
import { RatingBadge } from '../components/Stars'
import TitleCard from '../components/TitleCard'
import { api } from '../lib/api'
import { useCity } from '../lib/city'
import { accentFor } from '../lib/palette'
import { fmtDuration } from '../lib/format'
import { useAsync } from '../lib/useAsync'

const SECTIONS = [
  { id: 'now', label: 'Now showing', icon: Flame, params: { kind: 'movie', status: 'now' } },
  { id: 'upcoming', label: 'Coming soon', icon: Sparkles, params: { kind: 'movie', status: 'upcoming' }, rail: true },
  { id: 'music', label: 'Music shows', icon: Music, params: { kind: 'music' } },
  { id: 'comedy', label: 'Stand-up comedy', icon: Mic2, params: { kind: 'comedy' } },
]

function Section({ section, language }) {
  const { city } = useCity()
  const { data, error, loading, reload } = useAsync(
    () => api.titles({ ...section.params, city, language }),
    [section.id, city, language],
  )
  const Icon = section.icon
  return (
    <section id={section.id} className="section">
      <div className="section-head">
        <h2>
          <Icon size={22} /> {section.label}
        </h2>
        {data && <span className="muted">{data.length} titles{city && !section.rail ? ` in ${city}` : ''}</span>}
      </div>
      {loading && !data && <CardSkeletons n={section.rail ? 4 : 6} />}
      {data?.length === 0 && <p className="muted">Nothing scheduled{city ? ` in ${city}` : ''} right now.</p>}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data && (
        <div className={section.rail ? 'card-rail' : 'card-grid'}>
          {data.map((t, i) => (
            <TitleCard key={t.id} title={t} index={i} />
          ))}
        </div>
      )}
    </section>
  )
}

function Hero({ language }) {
  const { city } = useCity()
  const { data, error, reload } = useAsync(
    () => api.titles({ kind: 'movie', status: 'now', city, language }),
    [city, language],
  )
  if (error) return <ErrorBox error={error} onRetry={reload} />
  const top = data?.slice().sort((a, b) => (b.avg_rating ?? 0) - (a.avg_rating ?? 0))[0]
  if (data && !top) return null
  if (!top) return <div className="hero skeleton" style={{ height: 320 }} />
  const [a, b] = accentFor(top)
  return (
    <motion.section className="hero" style={{ '--a': a, '--b': b }} initial={{ opacity: 0, scale: 0.98 }} animate={{ opacity: 1, scale: 1 }}>
      <div className="hero-copy">
        <span className="chip chip-glow">
          <Flame size={13} /> Trending now
        </span>
        <motion.h1 initial={{ y: 30, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ type: 'spring', stiffness: 200, damping: 20, delay: 0.1 }}>
          {top.name}
        </motion.h1>
        <p className="hero-tag">{top.tagline}</p>
        <p className="muted">
          {top.language} · {top.genres.join(', ')} · {fmtDuration(top.duration_min)}
        </p>
        <div className="hero-actions">
          <Link to={`/title/${top.id}`} className="btn btn-primary">
            Book now <ArrowRight size={18} />
          </Link>
          <RatingBadge avg={top.avg_rating} count={top.rating_count} />
        </div>
      </div>
      <motion.div
        className="hero-poster"
        initial={{ rotate: 10, y: 40, opacity: 0 }}
        animate={{ rotate: [3, -2, 3], y: [0, -12, 0], opacity: 1 }}
        transition={{ duration: 6, repeat: Infinity, ease: 'easeInOut', opacity: { duration: 0.5 } }}
        whileHover={{ scale: 1.04 }}
      >
        <Poster title={top} size="lg" />
      </motion.div>
    </motion.section>
  )
}

const TICKER = ['Now showing', 'Live music', 'Stand-up nights', 'Fresh drops', 'Book in 60 sec', 'Hyderabad', 'Bengaluru']

function Marquee() {
  const items = [...TICKER, ...TICKER, ...TICKER, ...TICKER]
  return (
    <div className="marquee" aria-hidden>
      <div className="marquee-track">
        {items.map((t, i) => (
          <span key={i}>{t} ✦</span>
        ))}
      </div>
    </div>
  )
}

function SearchResults({ q }) {
  const { city } = useCity()
  const { data, error, loading, reload } = useAsync(() => api.titles({ q, city }), [q, city])
  return (
    <section className="section">
      <div className="section-head">
        <h2>Results for “{q}”</h2>
        {data && <span className="muted">{data.length} found</span>}
      </div>
      {loading && <CardSkeletons />}
      {error && <ErrorBox error={error} onRetry={reload} />}
      {data?.length === 0 && (
        <div className="empty">
          <Clapperboard size={40} />
          <p>Nothing matches that yet. Try a genre, language or artist.</p>
        </div>
      )}
      {data?.length > 0 && (
        <div className="card-grid">
          {data.map((t, i) => (
            <TitleCard key={t.id} title={t} index={i} />
          ))}
        </div>
      )}
    </section>
  )
}

function LanguageBar({ value, onChange }) {
  const { data: languages } = useAsync(() => api.languages(), [])
  const options = ['', ...(languages ?? []).filter((l) => !['Instrumental', 'Multi'].includes(l))]
  return (
    <div className="lang-bar" role="radiogroup" aria-label="Language">
      <span className="muted small lang-label">
        <Languages size={15} /> Language
      </span>
      {options.map((l) => (
        <button key={l || 'all'} role="radio" aria-checked={value === l} className={`pill ${value === l ? 'active' : ''}`} onClick={() => onChange(l)}>
          {l || 'All'}
        </button>
      ))}
    </div>
  )
}

export default function Home() {
  const [language, setLanguageState] = useState(() => localStorage.getItem('cv_lang') ?? '')
  const setLanguage = (l) => {
    localStorage.setItem('cv_lang', l)
    setLanguageState(l)
  }
  const [params] = useSearchParams()
  const q = params.get('q')
  if (q) return <div className="page">{<SearchResults q={q} />}</div>
  return (
    <div className="page">
      <Hero language={language} />
      <Marquee />
      <LanguageBar value={language} onChange={setLanguage} />
      <nav className="jump-chips" aria-label="Sections">
        {SECTIONS.map(({ id, label, icon: Icon }) => (
          <a key={id} href={`#${id}`} className="pill">
            <Icon size={15} /> {label}
          </a>
        ))}
      </nav>
      {SECTIONS.map((s) => (
        <Section key={s.id} section={s} language={language} />
      ))}
    </div>
  )
}
