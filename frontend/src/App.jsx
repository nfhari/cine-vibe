import { AnimatePresence, motion } from 'framer-motion'
import { Search, Ticket, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, Route, Routes, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import CityPicker from './components/CityPicker'
import Home from './pages/Home'
import MyTickets from './pages/MyTickets'
import SeatsPage from './pages/SeatsPage'
import TicketPage from './pages/TicketPage'
import TitlePage from './pages/TitlePage'

function SearchBar() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const [q, setQ] = useState(params.get('q') ?? '')

  useEffect(() => {
    setQ(params.get('q') ?? '')
  }, [params])

  // Live search: update the URL as the user types (debounced).
  useEffect(() => {
    const current = params.get('q') ?? ''
    if (q.trim() === current) return
    const t = setTimeout(() => navigate(q.trim() ? `/?q=${encodeURIComponent(q.trim())}` : '/', { replace: true }), 300)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q])

  return (
    <form className="search" role="search" onSubmit={(e) => e.preventDefault()}>
      <Search size={18} />
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Search movies, artists, comedians, languages…"
        aria-label="Search"
      />
      {q && (
        <button type="button" className="icon-btn" onClick={() => setQ('')} aria-label="Clear search">
          <X size={16} />
        </button>
      )}
    </form>
  )
}

export default function App() {
  const location = useLocation()
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' })
  }, [location.pathname])

  return (
    <>
      <div className="bg-blobs" aria-hidden>
        <span />
        <span />
        <span />
      </div>
      <header className="topbar">
        <Link to="/" className="logo" aria-label="CineVibe home">
          <span className="logo-mark">🎟️</span>
          <span>
            Cine<b>Vibe</b>
          </span>
        </Link>
        <SearchBar />
        <CityPicker />
        <Link to="/tickets" className="btn btn-ghost small my-tickets">
          <Ticket size={16} /> <span>My tickets</span>
        </Link>
      </header>
      <main>
        <AnimatePresence mode="wait">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 18, scale: 0.985, filter: 'blur(4px)' }}
            animate={{ opacity: 1, y: 0, scale: 1, filter: 'blur(0px)' }}
            exit={{ opacity: 0, y: -10, filter: 'blur(4px)' }}
            transition={{ type: 'spring', stiffness: 260, damping: 28, mass: 0.8 }}
          >
            <Routes location={location}>
              <Route path="/" element={<Home />} />
              <Route path="/title/:id" element={<TitlePage />} />
              <Route path="/show/:id/seats" element={<SeatsPage />} />
              <Route path="/ticket/:code" element={<TicketPage />} />
              <Route path="/tickets" element={<MyTickets />} />
              <Route path="*" element={<p className="page muted">Page not found.</p>} />
            </Routes>
          </motion.div>
        </AnimatePresence>
      </main>
      <footer className="footer muted">
        CineVibe · Movies, music & comedy · Demo payments only · Film data and posters from TMDB.
        This product uses the TMDB API but is not endorsed or certified by TMDB.
      </footer>
    </>
  )
}
