# AI review guidelines: TicketBookingApp

Stack: React (Vite) in `frontend/`, FastAPI + PostgreSQL in `backend/`.

## BLOCKER (never approve)
- Seat double-booking risk: seat holds/bookings must be atomic (row locks, `SELECT ... FOR UPDATE`, unique constraint on show+seat for confirmed bookings, or equivalent). Holds must expire after 2 minutes and paid seats must stay unavailable.
- Security: SQL built by string formatting, missing auth on booking/payment/rating endpoints, secrets or keys in code, CORS `*` with credentials, XSS via `dangerouslySetInnerHTML`.
- Payment/booking state changes without server-side validation (never trust client prices, seat counts or hold timers).
- Schema change without a migration, or a destructive migration without a note.
- Code that cannot run: syntax errors, broken imports, unhandled promise that breaks a page.

## MAJOR (request changes)
- New endpoint or business rule with no test.
- N+1 queries or unbounded lists (movies, shows, seats) without pagination/limits.
- Timezone bugs in showtimes (store UTC, display local).
- Accessibility regressions: images without `alt`, buttons without labels, seat map not keyboard usable.
- UI that breaks on mobile widths (< 400px).

## MINOR (comment, still approve)
- Naming, small duplication, missing types, style nits, small perf ideas.

Keep comments short and specific, suggest the fix. Do not comment on formatting the linters already enforce.
