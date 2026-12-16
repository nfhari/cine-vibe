from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .routers import bookings, shows, titles


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Demo data on first boot (e.g. a fresh Render/Neon DB). Set SEED_DEMO_DATA=false to skip.
    if get_settings().seed_demo_data:
        from .seed import seed

        try:
            seed()
        except Exception as exc:  # never block startup on demo data
            print(f"Demo seed skipped: {exc}")
    yield


app = FastAPI(
    lifespan=lifespan,
    title="CineVibe API",
    version="0.1.0",
    description="Movie, music show and stand-up comedy ticket booking.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(titles.router)
app.include_router(titles.cities_router)
app.include_router(shows.router)
app.include_router(bookings.router)


@app.get("/health", tags=["meta"])
@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok"}
