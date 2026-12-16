import { AnimatePresence, motion } from 'framer-motion'
import { Minus, Plus, X } from 'lucide-react'
import { useState } from 'react'
import { fmtDate, fmtTime } from '../lib/format'

const EMOJI = ['🙂', '👯', '👨‍👩‍👦', '👨‍👩‍👧‍👦', '🎉', '🎉', '🥳', '🥳', '🚌', '🚌']

/** Feature 3: ask how many tickets before the seat map. */
export default function TicketCountModal({ open, slot, venue, onClose, onConfirm }) {
  const [count, setCount] = useState(2)
  return (
    <AnimatePresence>
      {open && (
        <motion.div className="modal-backdrop" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}>
          <motion.div
            className="modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="count-title"
            initial={{ y: 60, opacity: 0, scale: 0.96 }}
            animate={{ y: 0, opacity: 1, scale: 1 }}
            exit={{ y: 60, opacity: 0 }}
            transition={{ type: 'spring', damping: 24, stiffness: 300 }}
            onClick={(e) => e.stopPropagation()}
          >
            <button className="icon-btn modal-close" onClick={onClose} aria-label="Close">
              <X size={18} />
            </button>
            <h2 id="count-title">How many seats?</h2>
            {slot && (
              <p className="muted">
                {venue?.name} · {fmtDate(slot.starts_at)} · {fmtTime(slot.starts_at)}
              </p>
            )}
            <motion.div key={count} className="count-emoji" initial={{ scale: 0.6, rotate: -10 }} animate={{ scale: 1, rotate: 0 }}>
              {EMOJI[count - 1]}
            </motion.div>
            <div className="count-picker">
              <button className="icon-btn big" onClick={() => setCount((c) => Math.max(1, c - 1))} aria-label="Fewer">
                <Minus />
              </button>
              <span className="count-value" aria-live="polite">{count}</span>
              <button className="icon-btn big" onClick={() => setCount((c) => Math.min(10, c + 1))} aria-label="More">
                <Plus />
              </button>
            </div>
            <div className="count-chips">
              {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
                <button key={n} className={`pill ${n === count ? 'active' : ''}`} onClick={() => setCount(n)}>
                  {n}
                </button>
              ))}
            </div>
            <button className="btn btn-primary wide" onClick={() => onConfirm(count)}>
              Select seats
            </button>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
