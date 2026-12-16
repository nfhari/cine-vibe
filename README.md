# CineVibe: movie, music and comedy ticket booking

React (Vite) web app for desktop and mobile, FastAPI backend, PostgreSQL database.

```
frontend/   React 19 + Vite, framer-motion animations, QR tickets, Google Maps embed
backend/    FastAPI + SQLAlchemy 2 + Alembic, seat-hold logic, pytest suite
docs/       ARCHITECTURE.md (design + schema), AUTOMATION_SETUP.md (CI/CD, review bot, daily bug mail)
```

## Features

| # | Feature | Where |
|---|---------|-------|
| 1 | Movie cards with poster and basic details | `frontend/src/pages/Home.jsx`, `components/TitleCard.jsx` |
| 2 | Click a poster to see theatres and timings | `pages/TitlePage.jsx`, `GET /api/titles/{id}/shows` |
| 3 | Pick a time, then choose how many tickets | `components/TicketCountModal.jsx` |
| 4 | Selected seats are frozen for other users; paid seats are disabled | `backend/app/seats.py`, `POST /api/shows/{id}/hold` |
| 5 | Unpaid seats are released after 2 minutes | `seats.py` (`SEAT_HOLD_SECONDS=120`), countdown in `pages/SeatsPage.jsx` |
| 6 | QR ticket with movie, poster, date, time, seats and people | `pages/TicketPage.jsx` |
| 7 | Theatre address on Google Maps with a Navigate button | `components/MapView.jsx` |
| 8 | Star ratings (one per user, editable) | `POST /api/titles/{id}/ratings` |
| 9 | Search bar, Now showing and Coming soon sections | `App.jsx` search, `GET /api/titles?status=now|upcoming&q=` |
| 10 | Music shows and stand-up comedy lists | `GET /api/titles?kind=music|comedy` |

Payments are mocked: any 12–19 digit card works; a card ending in `0000` is declined so you can try the error path.
Users are anonymous guests (an id kept in localStorage and sent as `X-User-Id`); swap in real auth later in `backend/app/deps.py`.

## Run locally

Prerequisites: Python 3.12+, Node 22+, and Docker Desktop (for PostgreSQL), or your own PostgreSQL 16 / a free Neon database.

```powershell
# 1. Database (PostgreSQL 16 in Docker on port 5432, data kept in a volume)
docker compose up -d db
# Without Docker: install PostgreSQL, then
#   psql -U postgres -c "CREATE USER app WITH PASSWORD 'app' CREATEDB;"
#   psql -U postgres -c "CREATE DATABASE moviebooking OWNER app;"
#   psql -U postgres -c "CREATE DATABASE moviebooking_test OWNER app;"

# 2. API  (http://localhost:8070/docs)
cd backend
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
copy .env.example .env
alembic upgrade head
python -m app.seed            # demo titles, venues, 4 days of shows (also runs on first boot)
uvicorn app.main:app --reload --port 8070

# 3. Web  (http://localhost:5273, proxies /api to :8070)
cd ..\frontend
npm install
npm run dev
```

Reseed with fresh dates any time: `python -m app.seed --reset` (dev only; drops tables).

## Checks

```powershell
cd backend;  ruff check . ; ruff format --check . ; pytest -q     # uses moviebooking_test
cd frontend; npm run lint ; npm test -- --run ; npm run build
```

The backend tests run against real Postgres because seat freezing relies on row locking. They include an
8-user race for one seat (exactly one wins), hold expiry, and paid seats becoming un-holdable.

## Environment variables

| Name | Where | Example |
|------|-------|---------|
| `DATABASE_URL` | backend | `postgresql://user:pass@host/db?sslmode=require` (Neon `postgres://` URLs are accepted) |
| `CORS_ORIGINS` | backend | `https://cinevibe.vercel.app,http://localhost:5273` |
| `SEAT_HOLD_SECONDS` | backend | `120` |
| `SEED_DEMO_DATA` | backend | `true` seeds an empty DB on startup |
| `TEST_DATABASE_URL` | backend tests | defaults to local `moviebooking_test` |
| `VITE_API_URL` | frontend | `https://cinevibe-api.onrender.com` (empty in local dev) |

## Deploy (free tiers)

- **Frontend → Vercel**: root directory `frontend`, framework Vite, set `VITE_API_URL`. `frontend/vercel.json` handles SPA routing.
- **API → Render**: `render.yaml` at the repo root (runs `alembic upgrade head` then uvicorn). Set `DATABASE_URL` and `CORS_ORIGINS`.
- **Database → Neon** free Postgres.

See `docs/AUTOMATION_SETUP.md` for the GitHub PR pipeline, auto code review, auto-merge and the daily bug email.

## Real films and posters (TMDB)

The demo films are fictional. To show real now-showing and upcoming Telugu, Hindi, Kannada,
Tamil, Malayalam and English films with their official posters:

1. Get a free key at https://www.themoviedb.org/settings/api (API Key or API Read Access Token).
2. Add it to `backend/.env` as `TMDB_API_KEY=...`.
3. From `backend/`, run `python -m app.tmdb_sync`.

Music and stand-up shows become demo listings headlined by real performers (Arijit Singh,
Devi Sri Prasad, Zakir Khan and others, see `PERFORMERS` in `backend/app/tmdb_sync.py`), with
the performer's TMDB photo as the poster. These listings are not real events.

This reloads the database (existing bookings are cleared). Theatres and showtimes stay demo data. Run it again any time to refresh the line-up.
