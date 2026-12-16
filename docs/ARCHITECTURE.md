# Architecture

```
 Browser (React SPA on Vercel)
   │  fetch /api/*  + X-User-Id header, polls seat map every 3 s
   ▼
 FastAPI (Render / any uvicorn host)
   │  SQLAlchemy 2, short transactions, conditional UPDATEs
   ▼
 PostgreSQL (Neon free tier)
```

## Data model

| Table | Purpose | Key columns |
|-------|---------|-------------|
| `titles` | Movies, music shows and stand-up specials (`kind`) | `release_date` (drives Now showing / Coming soon), `genres`, `language`, `cast_info`, `accent` (poster gradient), `poster_url` |
| `venues` | Theatres, clubs, arenas | `address`, `lat`, `lng` (Google Maps), `seat_rows`, `seats_per_row` |
| `shows` | One screening or performance | `title_id`, `venue_id`, `starts_at` (UTC), `format`, `price`, `premium_price` |
| `show_seats` | One row per seat per show | `status` (available / held / booked), `held_by`, `hold_expires_at`, `booking_id`; unique (`show_id`, `label`) |
| `bookings` | Paid booking, encoded in the QR | `code` (TKT-XXXXXXXX), `user_id`, `seat_labels`, `ticket_count`, `amount`, `payment_ref` |
| `ratings` | 1–5 stars | unique (`title_id`, `user_id`), check 1–5 |

Full DDL: `backend/schema.sql`. Migrations: `backend/migrations` (Alembic).

## Seat freezing (features 4 and 5)

1. As soon as a user taps a seat, the web app calls `POST /api/shows/{id}/hold` with the full current selection.
2. The API runs one conditional `UPDATE show_seats SET status='held', held_by=:user, hold_expires_at=:deadline
   WHERE show_id=:id AND label IN (...) AND (status='available' OR (status='held' AND hold_expires_at <= now()))`.
   If fewer rows changed than seats requested, the transaction rolls back and returns `409` with the taken seats.
   Postgres row locks make concurrent requests for the same seat serialize, so only one user can win.
3. The deadline is set once (2 minutes) and kept when the user changes their selection, so re-clicking cannot extend it.
4. Other users see held seats as locked (amber) on their next poll (every 3 s).
5. `POST /api/bookings` locks the user's still-valid held rows (`SELECT ... FOR UPDATE`), takes the mock payment and
   flips them to `booked`. An expired hold returns `410` and the UI shows "Time's up".
6. No background job is needed: a held seat past its deadline counts as free everywhere, and expired rows are swept
   back to `available` whenever a seat map is read. This works on serverless hosts that cannot run timers.

Later improvement: replace polling with WebSockets or Postgres `LISTEN/NOTIFY` (e.g. via Supabase Realtime) for instant updates.

## API

Interactive docs at `/docs` when the API runs.

| Method | Path | Notes |
|--------|------|-------|
| GET | `/health`, `/api/health` | liveness |
| GET | `/api/titles?kind=&status=now\|upcoming&q=` | lists + search |
| GET | `/api/titles/{id}` | detail, `my_rating` |
| GET | `/api/titles/{id}/shows?on=YYYY-MM-DD` | venues with show slots and seats left |
| POST | `/api/titles/{id}/ratings` | `{stars}` upsert |
| GET | `/api/shows/{id}` | show + title + venue |
| GET | `/api/shows/{id}/seats` | live seat map, `my_hold_expires_at`, `server_time` |
| POST / DELETE | `/api/shows/{id}/hold` | freeze / release my seats |
| POST | `/api/bookings` | pay + confirm |
| GET | `/api/bookings`, `/api/bookings/{code}` | my bookings, ticket lookup (QR scan) |

## Frontend

- `src/pages`: Home (hero, search results, 4 sections), TitlePage (details, rating, day tabs, venues, maps),
  SeatsPage (seat map, countdown, payment sheet), TicketPage (QR, print, save, map), MyTickets.
- Posters: the seed data is fictional, so posters are generated from each title's gradient; set `poster_url` to use real art.
- Design: dark base with pink / violet / cyan gradients, Space Grotesk + Inter, framer-motion page and card
  transitions, reduced-motion support, mobile layout with bottom sheets.

## Suggested task split

| Area | Owner |
|------|-------|
| Alembic migrations, indexes, seat-hold SQL review, Neon setup | DB specialist |
| Pages, components, animations, accessibility | UI developer |
| API endpoints, payments integration, auth | Developers 1 and 2 |
| pytest + vitest + Playwright E2E (two-user seat race, 2-minute expiry) | QA |
